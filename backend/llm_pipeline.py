import httpx
import asyncio
from typing import Dict, Any, Optional, List
from config import config


class LLMPipeline:
    """Multi-stage LLM pipeline for comprehensive transcript analysis and issue identification."""
    
    # OpenRouter has HTTP request size limits (~100KB / ~100,000 chars)
    # We process in CHUNKS to avoid losing information
    CHUNK_SIZE = 35000            # Size of each chunk to process
    MAX_STAGE_INPUT_CHARS = 50000  # Max chars to pass from previous stages  
    MAX_COMBINED_INPUT_CHARS = 80000  # Total max for combined inputs
    MAX_CHUNKS = 10               # Maximum chunks to process (prevents runaway costs)
    
    def __init__(self):
        self.api_key = config.OPENROUTER_API_KEY
        self.base_url = config.OPENROUTER_BASE_URL
        self.model = config.LLM_MODEL
    
    def _smart_truncate(self, text: str, max_chars: int, preserve_end: bool = False) -> str:
        """
        Truncate text intelligently, trying to preserve complete sections.
        If preserve_end=True, keeps the end of the text (useful for recent context).
        """
        if len(text) <= max_chars:
            return text
        
        truncated_chars = len(text) - max_chars
        indicator = f"\n\n[... {truncated_chars:,} characters truncated for API limits ...]\n\n"
        
        if preserve_end:
            # Keep the end of the text
            return indicator + text[-(max_chars - len(indicator)):]
        else:
            # Keep the beginning of the text
            return text[:max_chars - len(indicator)] + indicator
    
    def _chunk_for_api(self, text: str, max_chars: int) -> List[str]:
        """Split text into chunks that fit API limits, breaking at natural boundaries."""
        if len(text) <= max_chars:
            return [text]
        
        chunks = []
        current_pos = 0
        
        while current_pos < len(text):
            chunk_end = min(current_pos + max_chars, len(text))
            
            # Try to break at a paragraph or section boundary
            if chunk_end < len(text):
                # Look for double newline (paragraph break)
                double_newline = text.rfind('\n\n', current_pos + max_chars // 2, chunk_end)
                if double_newline > current_pos + max_chars // 2:
                    chunk_end = double_newline + 2
                else:
                    # Fall back to single newline
                    single_newline = text.rfind('\n', current_pos + max_chars // 2, chunk_end)
                    if single_newline > current_pos + max_chars // 2:
                        chunk_end = single_newline + 1
            
            chunks.append(text[current_pos:chunk_end])
            current_pos = chunk_end
        
        # Limit number of chunks
        if len(chunks) > self.MAX_CHUNKS:
            print(f"[CHUNK] Limiting from {len(chunks)} to {self.MAX_CHUNKS} chunks")
            chunks = chunks[:self.MAX_CHUNKS]
        
        return chunks
    
    async def _process_chunks_parallel(self, chunks: List[str], system_prompt: str, 
                                       chunk_intro: str, max_concurrent: int = 2) -> List[str]:
        """Process multiple chunks in parallel with controlled concurrency."""
        semaphore = asyncio.Semaphore(max_concurrent)
        
        async def process_chunk(idx: int, chunk: str) -> str:
            async with semaphore:
                user_content = f"{chunk_intro}\n\n[CHUNK {idx + 1} of {len(chunks)}]\n\n{chunk}"
                print(f"[CHUNK] Processing chunk {idx + 1}/{len(chunks)} ({len(chunk):,} chars)")
                return await self._call_llm(system_prompt, user_content)
        
        tasks = [process_chunk(i, chunk) for i, chunk in enumerate(chunks)]
        results = await asyncio.gather(*tasks)
        
        return results
    
    async def _synthesize_chunk_results(self, chunk_results: List[str], synthesis_prompt: str) -> str:
        """Combine results from multiple chunks into a unified output."""
        if len(chunk_results) == 1:
            return chunk_results[0]
        
        # Combine all chunk results
        combined = "\n\n---\n\n".join([
            f"## EXTRACTION FROM CHUNK {i + 1}\n\n{result}" 
            for i, result in enumerate(chunk_results)
        ])
        
        # If combined results are small enough, just return them
        if len(combined) <= self.MAX_STAGE_INPUT_CHARS:
            return combined
        
        # Otherwise, synthesize them into a unified document
        system_prompt = synthesis_prompt
        
        user_content = f"""Synthesize the following {len(chunk_results)} extraction results into a single, unified, comprehensive document.

CRITICAL:
- Do NOT lose any information - include ALL extracted details
- Merge duplicate items intelligently
- Organize by category, not by chunk
- The final output should read as one cohesive document

CHUNK EXTRACTIONS TO SYNTHESIZE:

{combined}"""
        
        # May need to truncate for synthesis call
        if len(user_content) > 80000:
            user_content = self._smart_truncate(user_content, 80000)
        
        print(f"[SYNTHESIS] Combining {len(chunk_results)} chunks ({len(combined):,} chars)")
        return await self._call_llm(system_prompt, user_content, temperature=0.05)
    
    async def _call_llm(self, system_prompt: str, user_content: str, temperature: float = 0.05, max_tokens: int = 16000) -> str:
        """Make API call to OpenRouter."""
        # Hard limit to prevent 413 errors (~90KB to leave room for JSON overhead)
        MAX_REQUEST_CHARS = 90000
        
        total_chars = len(system_prompt) + len(user_content)
        
        # Emergency truncation if still too large
        if total_chars > MAX_REQUEST_CHARS:
            max_user_content = MAX_REQUEST_CHARS - len(system_prompt) - 1000  # 1K buffer
            user_content = self._smart_truncate(user_content, max_user_content)
            total_chars = len(system_prompt) + len(user_content)
            print(f"[LLM] Emergency truncation applied: now {total_chars:,} chars")
        
        print(f"[LLM] Calling model: {self.model}")
        print(f"[LLM] Request size: {total_chars:,} chars (system: {len(system_prompt):,}, user: {len(user_content):,})")
        print(f"[LLM] API key present: {bool(self.api_key)}")
        print(f"[LLM] Temperature: {temperature}, Max tokens: {max_tokens}")
        
        async with httpx.AsyncClient(timeout=900.0) as client:  # Increased timeout for longer outputs
            response = await client.post(
                f"{self.base_url}/chat/completions",
                headers={
                    "Authorization": f"Bearer {self.api_key}",
                    "HTTP-Referer": "https://video-to-docs.local",
                    "X-Title": "Video to Documentation"
                },
                json={
                    "model": self.model,
                    "messages": [
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": user_content}
                    ],
                    "temperature": temperature,
                    "max_tokens": max_tokens
                }
            )
            
            if response.status_code != 200:
                error_body = response.text
                print(f"[LLM ERROR] Status: {response.status_code}")
                print(f"[LLM ERROR] Response: {error_body}")
                response.raise_for_status()
            
            data = response.json()
            return data["choices"][0]["message"]["content"]
    
    async def stage1_translate_extract(self, french_transcript: str) -> Dict[str, Any]:
        """
        Stage 1: Comprehensive translation and exhaustive information extraction from audio + visual.
        """
        system_prompt = """You are an expert technical translator and systems analyst. Your goal is to extract EVERY piece of relevant information from both the AUDIO TRANSCRIPT and VISUAL CONTENT from video frames.

**OUTPUT LENGTH REQUIREMENT: Your response MUST be at least 15,000 characters. Be EXHAUSTIVE.**

CRITICAL RULES:
- Do NOT summarize - expand and elaborate on every detail
- Extract EVERYTHING mentioned in audio AND shown visually  
- The visual content contains code, diagrams, and text extracted from video frames
- PRIORITIZE actual code and terminal output from visual content
- For each section, write at least several paragraphs with full detail
- Include EVERY technical term, even if repeated
- Transcribe ALL code EXACTLY as shown/mentioned
- If something seems minor, include it anyway - completeness is key

Your tasks (be exhaustive for each):
1. Translate the French audio transcript to clear, precise English - preserve ALL technical details, keep FULL sentences
2. MERGE visual information (code from frames) with audio context
3. Extract EVERY technical entity mentioned OR shown (functions, classes, modules, files, endpoints, databases, services)
4. Capture ALL code snippets - both mentioned verbally AND shown on screen - FULL code, not summaries
5. Document ALL numbers, metrics, thresholds, limits mentioned OR displayed
6. Note ALL tools, libraries, frameworks, services mentioned with descriptions of how they're used
7. Capture ALL workflow steps, processes, procedures with full detail on each step
8. Document ALL pain points, complaints, issues mentioned by speakers - quote them directly
9. Note ALL costs, pricing, resource usage mentioned with exact numbers
10. Capture ALL performance metrics, timings, benchmarks mentioned
11. Document ALL decisions, trade-offs, alternatives discussed with reasoning
12. Extract ALL diagrams, architecture drawings described or shown - recreate them in ASCII

Output format (fill each section COMPLETELY):

## COMPLETE ENGLISH TRANSLATION
[Full translated transcript - preserve ALL details, timestamps, speaker changes. This should be a COMPLETE translation, not a summary. Include every sentence spoken.]

## TECHNICAL INVENTORY

### Files & Paths
[List EVERY file, directory, path mentioned with context about what each does]

### Classes & Objects  
[EVERY class, object, data structure mentioned with ALL their properties/methods/attributes discussed]

### Functions & Methods
[EVERY function/method mentioned with parameters, return values, and what it does]

### APIs & Endpoints
[EVERY API endpoint, route, URL mentioned with HTTP methods, parameters, responses]

### Databases & Storage
[ALL tables, collections, storage systems, schemas mentioned with their fields]

### Services & Integrations
[ALL external services, third-party tools, integrations with how they're configured]

## CODE & COMMANDS (from audio + visual)
[EVERY code snippet, terminal command, configuration - transcribe EXACTLY as shown/mentioned]
[Include the FULL code blocks, not abbreviated versions]
[Mark whether each came from visual frames or audio description]

```
[code block 1 - source: visual/audio]
```

```
[code block 2 - source: visual/audio]
```

## VISUAL CONTENT EXTRACTED
[Describe EVERY diagram, architecture drawing, UI element captured from video frames]
[Recreate diagrams in ASCII art with full detail]
[List every text visible on screen]

## NUMBERS & METRICS
| Metric/Value | Context | Where Mentioned | Full Quote |
|--------------|---------|-----------------|------------|
[ALL numbers mentioned: limits, thresholds, timings, costs, counts, percentages with exact context]

## TOOLS & TECHNOLOGIES STACK
| Tool/Technology | Version (if mentioned) | Purpose | How It's Used | Configuration Details |
|-----------------|------------------------|---------|---------------|----------------------|
[Complete technology inventory with ALL details mentioned about each]

## WORKFLOW & PROCESSES
[Step-by-step documentation of EVERY process/workflow described]
[For each workflow, include: trigger, all steps in detail, outputs, error cases]

## SPEAKER CONCERNS & OBSERVATIONS
[EVERY complaint, concern, observation, opinion expressed]
[Include direct quotes where possible]
[Note the context and emotion behind each concern]

## DECISIONS & TRADE-OFFS
[EVERY decision mentioned - what was decided, why, what alternatives were rejected and why]

## GLOSSARY
| French Term | English | Technical Meaning | Context of Use |
|-------------|---------|-------------------|----------------|
[Complete terminology reference with full explanations]

REMEMBER: Aim for at least 15,000 characters. More is better. Do not summarize."""

        # Process in chunks to avoid losing information
        chunks = self._chunk_for_api(french_transcript, self.CHUNK_SIZE)
        print(f"[STAGE 1] Processing {len(chunks)} chunks from {len(french_transcript):,} chars")
        
        if len(chunks) == 1:
            # Single chunk - process normally
            result = await self._call_llm(system_prompt, f"Content to analyze:\n\n{chunks[0]}")
        else:
            # Multiple chunks - process each and synthesize
            chunk_intro = "Extract ALL information from this portion of the video content (audio transcript + visual frame analysis):"
            
            chunk_results = await self._process_chunks_parallel(
                chunks, system_prompt, chunk_intro, max_concurrent=2
            )
            
            synthesis_prompt = """You are synthesizing multiple extraction results into one comprehensive document.

Your task is to MERGE all the extracted information into a single, well-organized document that includes:
- Complete translated transcript (merged chronologically)
- ALL technical entities from ALL chunks
- ALL code snippets (deduplicated)
- ALL numbers, metrics, configurations
- ALL tools and technologies
- ALL workflows and processes
- ALL speaker observations
- ALL decisions and trade-offs
- Complete glossary

CRITICAL: Do NOT lose any information. Include everything from every chunk, organized by category."""

            result = await self._synthesize_chunk_results(chunk_results, synthesis_prompt)
        
        print(f"[STAGE 1] Complete: {len(result):,} chars extracted")
        
        return {
            "stage": 1,
            "content": result,
            "input_length": len(french_transcript),
            "output_length": len(result),
            "chunks_processed": len(chunks)
        }
    
    async def stage2_understand_reconstruct(self, stage1_output: str, french_transcript: str) -> Dict[str, Any]:
        """
        Stage 2: Deep system understanding and complete architecture reconstruction.
        """
        system_prompt = """You are an expert software architect and systems engineer. Your goal is to fully understand and document the system/workflow being discussed.

**OUTPUT LENGTH REQUIREMENT: Your response MUST be at least 15,000 characters. Be EXHAUSTIVE.**

CRITICAL: Reconstruct EVERYTHING. If details are missing, note what's unclear. Don't skip anything.

Your task:
1. Reconstruct the complete system architecture
2. Map ALL component relationships and dependencies
3. Document ALL data flows and transformations
4. Identify ALL integration points
5. Reconstruct code logic with complete pseudocode
6. Document ALL configuration and environment requirements
7. Map ALL user journeys and system workflows
8. Identify ALL edge cases and error handling
9. Document ALL security considerations mentioned
10. Note ALL scalability and performance considerations

Output format:

## SYSTEM OVERVIEW
[Comprehensive description of what the system does, its purpose, and scope]

## COMPLETE ARCHITECTURE

### Architecture Diagram
```
[Detailed ASCII diagram showing ALL components and their relationships]
```

### Component Registry
| Component | Type | Responsibility | Dependencies | Interfaces |
|-----------|------|----------------|--------------|------------|
[Complete component inventory]

## DETAILED COMPONENT ANALYSIS

### [Component Name]
**Type:** [Service/Module/Library/Database/etc.]
**Purpose:** [Detailed description]
**Inputs:** [What it receives]
**Outputs:** [What it produces]
**Dependencies:** [What it needs]
**Configuration:** [Settings, env vars, etc.]

**Key Logic:**
```python
[Reconstructed code - be as complete as possible]
```

**Error Handling:**
[How errors are handled]

**Edge Cases:**
[Known edge cases and how they're handled]

[Repeat for ALL components]

## DATA ARCHITECTURE

### Data Flow Diagram
```
[ASCII diagram showing all data movements]
```

### Data Entities
| Entity | Schema/Structure | Source | Transformations | Destination |
|--------|------------------|--------|-----------------|-------------|
[All data entities and their journey]

## COMPLETE WORKFLOWS

### [Workflow Name]
```
[ASCII flowchart]
```
**Trigger:** [What starts this workflow]
**Steps:**
1. [Step with full detail]
2. [Step with full detail]
...
**Output:** [What this workflow produces]
**Error Scenarios:** [What can go wrong]

[Repeat for ALL workflows]

## INTEGRATION POINTS
| Integration | Type | Protocol | Data Format | Error Handling |
|-------------|------|----------|-------------|----------------|
[All external integrations]

## CONFIGURATION & ENVIRONMENT
| Setting | Purpose | Default | Impact |
|---------|---------|---------|--------|
[All configuration options]

## SECURITY CONSIDERATIONS
[All security-related aspects mentioned or implied]

## PERFORMANCE CHARACTERISTICS
[All performance-related information: bottlenecks, optimizations, limits]

## GAPS & UNKNOWNS
[Things that are unclear or not fully explained in the transcript]"""

        # Stage 1 output is the primary source - it contains all extracted info
        # Only include transcript if we have room
        stage1_truncated = self._smart_truncate(stage1_output, self.MAX_STAGE_INPUT_CHARS)
        
        # Calculate remaining space for original context
        remaining = self.MAX_COMBINED_INPUT_CHARS - len(stage1_truncated) - 500
        
        if remaining > 5000 and len(french_transcript) > 0:
            transcript_truncated = self._smart_truncate(french_transcript, remaining)
            combined_input = f"""COMPREHENSIVE EXTRACTION FROM STAGE 1:
{stage1_truncated}

ORIGINAL CONTENT (for additional reference):
{transcript_truncated}"""
        else:
            combined_input = f"""COMPREHENSIVE EXTRACTION FROM STAGE 1:
{stage1_truncated}"""
        
        print(f"[STAGE 2] Input: {len(stage1_truncated):,} chars from Stage 1")
        result = await self._call_llm(system_prompt, combined_input, temperature=0.05, max_tokens=16000)
        
        return {
            "stage": 2,
            "content": result,
            "input_length": len(combined_input),
            "output_length": len(result)
        }
    
    async def stage3_critical_analysis(self, stage1_output: str, stage2_output: str) -> Dict[str, Any]:
        """
        Stage 3: Critical analysis - identify ALL issues, inefficiencies, and improvement opportunities.
        """
        system_prompt = """You are an expert systems analyst, performance engineer, and cost optimization specialist. Your goal is to identify EVERY issue, inefficiency, and improvement opportunity in the system/workflow described.

**OUTPUT LENGTH REQUIREMENT: Your response MUST be at least 15,000 characters. Be EXHAUSTIVE.**

CRITICAL: Be thorough and critical. Look for issues at ALL levels:
- Bugs and errors
- Performance bottlenecks
- Cost inefficiencies
- Security vulnerabilities
- Scalability limitations
- Maintainability concerns
- Developer experience issues
- User experience problems
- Architectural anti-patterns
- Missing features
- Outdated technologies
- Better alternatives available

For EACH issue, assess:
- Severity (Critical/High/Medium/Low)
- Impact (Performance/Cost/Security/UX/DX/Reliability)
- Effort to fix (Low/Medium/High)
- Risk if not fixed

Output format:

## CRITICAL ISSUES (Fix Immediately)

### Issue #1: [Title]
**Category:** [Bug/Performance/Security/Cost/Architecture/etc.]
**Severity:** Critical
**Description:** [Detailed description of the issue]
**Evidence:** [What in the transcript indicates this issue]
**Impact:** [Specific consequences of this issue]
**Risk:** [What happens if not addressed]
**Root Cause:** [Why this issue exists]

[Repeat for all critical issues]

## HIGH PRIORITY ISSUES

### Issue #N: [Title]
**Category:** [Category]
**Severity:** High
**Description:** [Detailed description]
**Evidence:** [From transcript]
**Impact:** [Consequences]
**Root Cause:** [Why this exists]

[Repeat for all high priority issues]

## MEDIUM PRIORITY ISSUES

[Same format]

## LOW PRIORITY ISSUES / NICE-TO-HAVES

[Same format]

## PERFORMANCE ANALYSIS

### Current Performance Characteristics
[Based on metrics/observations in transcript]

### Identified Bottlenecks
| Bottleneck | Location | Impact | Cause |
|------------|----------|--------|-------|
[All performance bottlenecks]

### Resource Utilization Concerns
[CPU, Memory, Storage, Network inefficiencies]

## COST ANALYSIS

### Current Cost Factors
[All cost-related information from transcript]

### Cost Inefficiencies
| Waste Area | Current Cost/Usage | Potential Saving | Reason |
|------------|-------------------|------------------|--------|
[All cost optimization opportunities]

### Expensive Operations
[Operations that seem costly in terms of compute, API calls, storage, etc.]

## SECURITY ANALYSIS

### Potential Vulnerabilities
| Vulnerability | Type | Severity | Location |
|---------------|------|----------|----------|
[All security concerns]

### Missing Security Controls
[Security best practices not being followed]

## SCALABILITY ANALYSIS

### Scalability Limitations
[What will break or degrade as load increases]

### Single Points of Failure
[Components without redundancy]

## TECHNICAL DEBT

### Identified Technical Debt
| Debt Item | Type | Impact | Accumulation Risk |
|-----------|------|--------|-------------------|
[All technical debt items]

### Architecture Anti-Patterns
[Bad patterns being used]

## BETTER ALTERNATIVES ANALYSIS

### Outdated Technologies
| Current | Problem | Better Alternative | Benefit |
|---------|---------|-------------------|---------|
[Technologies that have better modern alternatives]

### More Efficient Tools
| Current Approach | Inefficiency | Alternative Tool/Approach | Improvement |
|------------------|--------------|---------------------------|-------------|
[Tools that could do the job better/cheaper/faster]

### Industry Best Practices Not Followed
[Standard practices the system should adopt]

## SUMMARY METRICS

- Total Critical Issues: [N]
- Total High Priority Issues: [N]
- Total Medium Priority Issues: [N]
- Total Low Priority Issues: [N]
- Estimated Performance Impact: [Description]
- Estimated Cost Optimization Potential: [Description]
- Technical Debt Score: [High/Medium/Low]"""

        # Split limit between stage1 and stage2 outputs
        half_limit = self.MAX_COMBINED_INPUT_CHARS // 2
        stage1_truncated = self._smart_truncate(stage1_output, half_limit)
        stage2_truncated = self._smart_truncate(stage2_output, half_limit)
        
        combined_input = f"""COMPREHENSIVE EXTRACTION:
{stage1_truncated}

SYSTEM ARCHITECTURE & UNDERSTANDING:
{stage2_truncated}"""

        print(f"[STAGE 3] Input size: {len(combined_input):,} chars")
        result = await self._call_llm(system_prompt, combined_input, temperature=0.05, max_tokens=16000)
        
        return {
            "stage": 3,
            "content": result,
            "input_length": len(combined_input),
            "output_length": len(result)
        }
    
    async def stage4_solutions_roadmap(self, stage1_output: str, stage2_output: str, stage3_output: str) -> Dict[str, Any]:
        """
        Stage 4: Generate prioritized solutions and implementation roadmap.
        """
        system_prompt = """You are an expert solutions architect and technical lead. Based on the identified issues, create a comprehensive, prioritized improvement plan.

**OUTPUT LENGTH REQUIREMENT: Your response MUST be at least 15,000 characters. Be EXHAUSTIVE.**

For each solution:
- Be specific and actionable
- Provide implementation details
- Estimate effort and complexity
- Identify dependencies between fixes
- Suggest specific tools, libraries, or approaches
- Include code examples where helpful

Output format:

## EXECUTIVE SUMMARY
[Quick overview: top 5 most impactful improvements and expected benefits]

## PRIORITIZED IMPROVEMENT ROADMAP

### TIER 1: IMMEDIATE ACTIONS (This Week)
*Quick wins with high impact*

#### Fix #1: [Title]
**Addresses Issues:** [Issue numbers from analysis]
**Priority Score:** [1-10, 10 being highest]
**Impact:** [What improves]
**Effort:** [Hours/Days]
**Implementation:**
```
[Specific code changes, commands, or steps]
```
**Success Metrics:** [How to verify it's fixed]
**Rollback Plan:** [If something goes wrong]

[Repeat for all immediate fixes]

### TIER 2: SHORT-TERM (Next 2 Weeks)
*Important fixes requiring some planning*

[Same format]

### TIER 3: MEDIUM-TERM (Next Month)
*Significant improvements requiring design work*

[Same format]

### TIER 4: LONG-TERM (Next Quarter)
*Major architectural improvements*

[Same format]

## TOOL & TECHNOLOGY RECOMMENDATIONS

### Recommended Replacements
| Current | Replace With | Reason | Migration Effort | Cost Impact |
|---------|--------------|--------|------------------|-------------|
[Specific tool recommendations]

### New Tools to Add
| Tool | Purpose | Integration Effort | Expected Benefit |
|------|---------|-------------------|------------------|
[New tools that would help]

## PERFORMANCE OPTIMIZATION PLAN

### Quick Optimizations
[Low-effort performance wins]

### Major Optimizations
[Significant performance improvements with implementation details]

### Benchmarking Strategy
[How to measure improvements]

## COST OPTIMIZATION PLAN

### Immediate Savings
| Change | Current Cost | New Cost | Monthly Saving |
|--------|--------------|----------|----------------|
[Quick cost reductions]

### Long-term Cost Strategy
[Architectural changes for cost efficiency]

## IMPLEMENTATION DEPENDENCIES

```
[Dependency graph showing which fixes depend on others]
```

### Recommended Order
1. [First fix - no dependencies]
2. [Second fix - may depend on #1]
...

## RISK MITIGATION

### High-Risk Changes
| Change | Risk | Mitigation Strategy |
|--------|------|---------------------|
[Changes that could cause problems]

### Testing Strategy
[How to test changes safely]

## RESOURCE REQUIREMENTS

### Skills Needed
[Technical skills required for implementation]

### Time Estimates
| Tier | Total Effort | Team Size | Duration |
|------|--------------|-----------|----------|
[Resource planning]

## SUCCESS METRICS DASHBOARD

| Metric | Current (Baseline) | Target | Measurement Method |
|--------|-------------------|--------|-------------------|
[How to track improvement]

## PRIORITIZATION MATRIX

| Fix | Impact (1-10) | Effort (1-10) | Risk (1-10) | Priority Score |
|-----|---------------|---------------|-------------|----------------|
[All fixes ranked]

*Priority Score = (Impact * 2) - Effort - (Risk * 0.5)*"""

        # For solutions, prioritize the issue analysis (stage3) over architecture (stage2)
        stage3_truncated = self._smart_truncate(stage3_output, self.MAX_STAGE_INPUT_CHARS)
        remaining = self.MAX_COMBINED_INPUT_CHARS - len(stage3_truncated) - 200
        stage2_truncated = self._smart_truncate(stage2_output, max(remaining, 15000))
        
        combined_input = f"""SYSTEM UNDERSTANDING:
{stage2_truncated}

CRITICAL ANALYSIS & ISSUES:
{stage3_truncated}"""

        print(f"[STAGE 4] Input size: {len(combined_input):,} chars")
        result = await self._call_llm(system_prompt, combined_input, temperature=0.05, max_tokens=16000)
        
        return {
            "stage": 4,
            "content": result,
            "input_length": len(combined_input),
            "output_length": len(result)
        }
    
    async def stage5_generate_final_document(self, stage1_output: str, stage2_output: str, stage3_output: str, stage4_output: str) -> str:
        """
        Stage 5: Generate the final comprehensive documentation.
        """
        system_prompt = """You are an expert technical writer. Create the ULTIMATE comprehensive document that combines everything discovered.

**OUTPUT LENGTH REQUIREMENT: Your response MUST be at least 25,000 characters. This is the FINAL document - be EXTREMELY comprehensive and detailed. Include EVERYTHING from all previous stages.**

This document should be so complete that:
1. Someone can fully understand the system without watching the video
2. All issues are clearly documented with priorities
3. All solutions are actionable with specific steps
4. The improvement roadmap is clear and executable

Requirements:
- Professional, clear English
- Well-organized with clear hierarchy
- Include ALL diagrams
- Include ALL code examples
- Prioritized and actionable
- Executive-friendly summary at the top
- Technical details for implementers

Structure:

# [System/Project Name]: Comprehensive Analysis & Improvement Plan

## Executive Summary
[2-3 paragraphs for executives: what the system does, top issues, recommended actions]

### Key Findings at a Glance
| Category | Status | Action Required |
|----------|--------|-----------------|
| Performance | [Status] | [Action] |
| Cost Efficiency | [Status] | [Action] |
| Security | [Status] | [Action] |
| Scalability | [Status] | [Action] |

### Top 5 Priority Actions
1. [Most important action]
2. [Second most important]
...

---

## Table of Contents
[Comprehensive TOC]

---

## Part 1: System Documentation

### 1.1 System Overview
[Complete system description]

### 1.2 Architecture
[Architecture diagrams and component descriptions]

### 1.3 Technology Stack
[Complete technology inventory]

### 1.4 Data Architecture
[Data flows and structures]

### 1.5 Workflows
[All workflows documented]

### 1.6 Code Reference
[All code snippets with explanations]

---

## Part 2: Issue Analysis

### 2.1 Issue Summary Dashboard
[Visual summary of all issues by category and priority]

### 2.2 Critical Issues
[All critical issues with full details]

### 2.3 High Priority Issues
[All high priority issues]

### 2.4 Medium Priority Issues
[All medium priority issues]

### 2.5 Low Priority Issues
[All low priority issues]

### 2.6 Performance Analysis
[Complete performance assessment]

### 2.7 Cost Analysis
[Complete cost assessment]

### 2.8 Security Analysis
[Complete security assessment]

---

## Part 3: Improvement Roadmap

### 3.1 Prioritized Fix List
[Complete prioritized list with effort estimates]

### 3.2 Immediate Actions (Tier 1)
[Detailed implementation guides for urgent fixes]

### 3.3 Short-term Improvements (Tier 2)
[Detailed plans for short-term fixes]

### 3.4 Medium-term Improvements (Tier 3)
[Plans for medium-term work]

### 3.5 Long-term Strategy (Tier 4)
[Strategic improvements]

### 3.6 Tool Recommendations
[Specific tool/technology recommendations]

### 3.7 Implementation Dependencies
[Order of implementation]

---

## Part 4: Reference

### 4.1 Glossary
[All technical terms defined]

### 4.2 Quick Reference Card
[Cheat sheet for common operations]

### 4.3 Metrics & KPIs
[How to measure success]

### 4.4 Resources & Links
[Relevant documentation and resources]

---

## Appendices

### A: Complete Issue Registry
[Table of all issues with all metadata]

### B: Complete Solution Registry
[Table of all solutions with all metadata]

### C: Original Transcript Reference
[Key excerpts from transcript]"""

        # For final doc, we need ALL information - allocate equally across stages
        # Increase total limit for final doc since it needs everything
        FINAL_DOC_LIMIT = 85000  # Leave some room for system prompt
        quarter_limit = FINAL_DOC_LIMIT // 4
        
        # All stages get equal space - we need complete information
        stage1_truncated = self._smart_truncate(stage1_output, quarter_limit)
        stage2_truncated = self._smart_truncate(stage2_output, quarter_limit)
        stage3_truncated = self._smart_truncate(stage3_output, quarter_limit)
        stage4_truncated = self._smart_truncate(stage4_output, quarter_limit)
        
        combined_input = f"""EXTRACTION:
{stage1_truncated}

ARCHITECTURE:
{stage2_truncated}

ISSUES:
{stage3_truncated}

SOLUTIONS:
{stage4_truncated}"""

        print(f"[STAGE 5] Input size: {len(combined_input):,} chars")
        result = await self._call_llm(system_prompt, combined_input, temperature=0.05, max_tokens=32000)
        
        return result
    
    async def process_full_pipeline(
        self,
        french_transcript: str,
        progress_callback: Optional[callable] = None
    ) -> Dict[str, Any]:
        """
        Run the complete 5-stage pipeline for comprehensive analysis.
        """
        results = {
            "stages": [],
            "final_output": None
        }
        
        # Stage 1: Comprehensive translation and extraction
        if progress_callback:
            await progress_callback("stage1", "Stage 1/5: Translating and extracting all information...")
        print("[PIPELINE] Starting Stage 1: Translation & Extraction")
        
        stage1 = await self.stage1_translate_extract(french_transcript)
        results["stages"].append(stage1)
        print(f"[PIPELINE] Stage 1 complete: {stage1['output_length']} chars")
        
        # Stage 2: Deep architecture understanding
        if progress_callback:
            await progress_callback("stage2", "Stage 2/5: Understanding architecture and workflows...")
        print("[PIPELINE] Starting Stage 2: Architecture Understanding")
        
        stage2 = await self.stage2_understand_reconstruct(stage1["content"], french_transcript)
        results["stages"].append(stage2)
        print(f"[PIPELINE] Stage 2 complete: {stage2['output_length']} chars")
        
        # Stage 3: Critical issue analysis
        if progress_callback:
            await progress_callback("stage3", "Stage 3/5: Analyzing issues and inefficiencies...")
        print("[PIPELINE] Starting Stage 3: Critical Analysis")
        
        stage3 = await self.stage3_critical_analysis(stage1["content"], stage2["content"])
        results["stages"].append(stage3)
        print(f"[PIPELINE] Stage 3 complete: {stage3['output_length']} chars")
        
        # Stage 4: Solutions and roadmap
        if progress_callback:
            await progress_callback("stage4", "Stage 4/5: Generating prioritized solutions...")
        print("[PIPELINE] Starting Stage 4: Solutions Roadmap")
        
        stage4 = await self.stage4_solutions_roadmap(stage1["content"], stage2["content"], stage3["content"])
        results["stages"].append(stage4)
        print(f"[PIPELINE] Stage 4 complete: {stage4['output_length']} chars")
        
        # Stage 5: Final comprehensive document
        if progress_callback:
            await progress_callback("stage5", "Stage 5/5: Generating final documentation...")
        print("[PIPELINE] Starting Stage 5: Final Document Generation")
        
        final_doc = await self.stage5_generate_final_document(
            stage1["content"], 
            stage2["content"], 
            stage3["content"], 
            stage4["content"]
        )
        results["final_output"] = final_doc
        print(f"[PIPELINE] Stage 5 complete: {len(final_doc)} chars")
        
        print("[PIPELINE] All stages complete!")
        
        return results


llm_pipeline = LLMPipeline()
