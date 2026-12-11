"""Explicitly opt into a configured external provider; no calls in the default demo."""
import argparse
import json
from pathlib import Path
from engine import read_source, llm_propose_lines, compatible_completion

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('source',type=Path)
    p.add_argument('--allow-external',action='store_true',help='Confirm source is authorized for external model processing')
    args=p.parse_args()
    if not args.allow_external: p.error('External processing requires --allow-external')
    print(json.dumps(llm_propose_lines(read_source(args.source),compatible_completion),indent=2))
