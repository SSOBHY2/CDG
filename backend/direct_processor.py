"""
Direct transcript processing - bypass video upload.
Use this if you already have a French transcript or want to test without WhisperX.
"""
import asyncio
import argparse
from pathlib import Path
from llm_pipeline import llm_pipeline


async def process_transcript(input_path: str, output_path: str = None):
    """Process a French transcript file directly."""
    
    input_file = Path(input_path)
    if not input_file.exists():
        print(f"Error: File not found: {input_path}")
        return
    
    if output_path is None:
        output_path = input_file.with_suffix('.md')
    
    print(f"📄 Reading transcript from: {input_path}")
    
    with open(input_file, 'r', encoding='utf-8') as f:
        french_transcript = f.read()
    
    print(f"📝 Transcript length: {len(french_transcript)} characters")
    print()
    
    async def progress_callback(stage: str, message: str):
        stage_emoji = {
            "stage1": "🔄",
            "stage2": "🏗️",
            "stage3": "📄"
        }
        emoji = stage_emoji.get(stage, "⚡")
        print(f"{emoji} {message}")
    
    print("🚀 Starting LLM pipeline...")
    print("=" * 50)
    
    result = await llm_pipeline.process_full_pipeline(
        french_transcript,
        progress_callback
    )
    
    print("=" * 50)
    print()
    
    with open(output_path, 'w', encoding='utf-8') as f:
        f.write(result["final_output"])
    
    print(f"✅ Documentation saved to: {output_path}")
    print()
    
    # Print stats
    for stage_result in result["stages"]:
        stage_num = stage_result["stage"]
        input_len = stage_result["input_length"]
        output_len = stage_result["output_length"]
        print(f"   Stage {stage_num}: {input_len:,} → {output_len:,} chars")
    
    print(f"   Final output: {len(result['final_output']):,} chars")


def main():
    parser = argparse.ArgumentParser(
        description="Process a French transcript directly (bypass video upload)"
    )
    parser.add_argument(
        "input",
        help="Path to French transcript file (.txt)"
    )
    parser.add_argument(
        "-o", "--output",
        help="Output path for Markdown file (default: same name with .md)"
    )
    
    args = parser.parse_args()
    
    asyncio.run(process_transcript(args.input, args.output))


if __name__ == "__main__":
    main()
