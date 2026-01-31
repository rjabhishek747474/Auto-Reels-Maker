#!/usr/bin/env python3
"""
Local AI Reel Cutter - Command Line Interface

Usage:
    python cli.py --url "https://youtube.com/watch?v=XXX"
    python cli.py --file "/path/to/video.mp4"
    python cli.py --url "https://youtube.com/watch?v=XXX" --auto-approve
    python cli.py --batch urls.txt --auto-approve
"""
import argparse
import asyncio
import sys
import os
import select
from typing import Optional

# Add backend to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'backend'))

from core.config import settings, ensure_directories
from core.session import session_manager, HighlightSegment
from services.pipeline import process_video, is_youtube_url
from services.transcription import get_gpu_status


def print_banner():
    """Print startup banner"""
    print("=" * 60)
    print("  LOCAL AI REEL CUTTER")
    print("  AI-powered video repurposing engine")
    print("=" * 60)
    
    gpu = get_gpu_status()
    if gpu["cuda_available"]:
        print(f"  GPU: {gpu['device_name']}")
    else:
        print("  GPU: Not available (using CPU)")
    print("=" * 60)


def approval_prompt(highlight: HighlightSegment) -> str:
    """
    Prompt user for approval with 15s timeout.
    
    Returns: "approve", "regenerate", or "skip"
    """
    print(f"\n{'=' * 60}")
    print("SELECTED SEGMENT:")
    print(f"  Time: {highlight.start:.0f}s - {highlight.end:.0f}s ({highlight.end - highlight.start:.0f}s duration)")
    print(f"  Score: {highlight.score:.2f}")
    print(f"  Reason: {highlight.reason}")
    print(f"{'=' * 60}\n")
    
    print("Options:")
    print("  [Enter/y] Approve and continue")
    print("  [r] Regenerate selection")
    print("  [n] Cancel")
    print(f"\nAuto-approving in {settings.auto_approve_timeout} seconds if no input...")
    
    try:
        # Try to use select for timeout (Unix)
        if sys.platform != 'win32':
            ready, _, _ = select.select([sys.stdin], [], [], settings.auto_approve_timeout)
            if ready:
                user_input = sys.stdin.readline().strip().lower()
                if user_input == 'r':
                    return "regenerate"
                elif user_input == 'n':
                    return "skip"
                else:
                    return "approve"
            else:
                print("\nTimeout - auto-approving")
                return "approve"
        else:
            # Windows fallback - just wait for input with a simpler approach
            import threading
            import queue
            
            result_queue = queue.Queue()
            
            def get_input():
                try:
                    user_input = input().strip().lower()
                    result_queue.put(user_input)
                except:
                    result_queue.put("")
            
            input_thread = threading.Thread(target=get_input, daemon=True)
            input_thread.start()
            input_thread.join(timeout=settings.auto_approve_timeout)
            
            if not result_queue.empty():
                user_input = result_queue.get()
                if user_input == 'r':
                    return "regenerate"
                elif user_input == 'n':
                    return "skip"
                else:
                    return "approve"
            else:
                print("\nTimeout - auto-approving")
                return "approve"
                
    except Exception:
        print("\nAuto-approving (input not available)")
        return "approve"


async def process_single(
    input_source: str,
    auto_approve: bool = False
) -> Optional[str]:
    """Process a single video"""
    ensure_directories()
    
    # Create session
    session = session_manager.create_session()
    print(f"\nSession ID: {session.id}")
    
    def on_progress(message: str):
        print(f"  {message}")
    
    def on_approval_needed(highlight: HighlightSegment) -> str:
        if auto_approve:
            print(f"  Auto-approved: {highlight.start:.0f}s - {highlight.end:.0f}s")
            return "approve"
        return approval_prompt(highlight)
    
    try:
        output = await process_video(
            session.id,
            input_source,
            auto_approve=auto_approve,
            on_progress=on_progress,
            on_approval_needed=on_approval_needed
        )
        
        if output:
            print(f"\n{'=' * 60}")
            print(f"✓ SUCCESS!")
            print(f"  Output: {output}")
            print(f"{'=' * 60}")
        
        return output
        
    except Exception as e:
        print(f"\n✗ ERROR: {e}")
        return None


async def process_batch(
    batch_file: str,
    auto_approve: bool = False
):
    """Process multiple URLs from a file"""
    if not os.path.exists(batch_file):
        print(f"Batch file not found: {batch_file}")
        return
    
    with open(batch_file, 'r') as f:
        urls = [line.strip() for line in f if line.strip() and not line.startswith('#')]
    
    print(f"\nBatch processing {len(urls)} videos...")
    
    results = []
    for i, url in enumerate(urls, 1):
        print(f"\n[{i}/{len(urls)}] Processing: {url}")
        try:
            output = await process_single(url, auto_approve=True)  # Always auto-approve in batch
            results.append((url, output, None))
        except Exception as e:
            results.append((url, None, str(e)))
    
    # Summary
    print(f"\n{'=' * 60}")
    print("BATCH PROCESSING COMPLETE")
    print(f"{'=' * 60}")
    
    success = sum(1 for _, output, _ in results if output)
    failed = len(results) - success
    
    print(f"  Successful: {success}")
    print(f"  Failed: {failed}")
    
    for url, output, error in results:
        if output:
            print(f"  ✓ {url} → {output}")
        else:
            print(f"  ✗ {url} → {error}")


def main():
    parser = argparse.ArgumentParser(
        description="Local AI Reel Cutter - CLI",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  %(prog)s --url "https://youtube.com/watch?v=XXX"
  %(prog)s --file "/path/to/video.mp4"
  %(prog)s --url "..." --auto-approve
  %(prog)s --batch urls.txt --auto-approve
        """
    )
    
    input_group = parser.add_mutually_exclusive_group(required=True)
    input_group.add_argument(
        '--url', '-u',
        help='YouTube video URL to process'
    )
    input_group.add_argument(
        '--file', '-f',
        help='Local video file path to process'
    )
    input_group.add_argument(
        '--batch', '-b',
        help='File containing URLs (one per line) for batch processing'
    )
    
    parser.add_argument(
        '--auto-approve', '-a',
        action='store_true',
        help='Automatically approve highlight selection without prompting'
    )
    
    parser.add_argument(
        '--output-dir', '-o',
        help=f'Output directory (default: {settings.output_dir})'
    )
    
    args = parser.parse_args()
    
    # Override output dir if specified
    if args.output_dir:
        settings.output_dir = args.output_dir
    
    print_banner()
    
    # Run processing
    if args.batch:
        asyncio.run(process_batch(args.batch, args.auto_approve))
    else:
        input_source = args.url or args.file
        asyncio.run(process_single(input_source, args.auto_approve))


if __name__ == "__main__":
    main()
