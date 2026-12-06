#!/usr/bin/env python3
"""Inspect advisory execution checkpoints, capability inventory and context budgets."""
import argparse
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from engines.adaptive_execution import checkpoint, capabilities, context_plan
from engines.common import read_json,json_text

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("command",choices=("checkpoint","capabilities","context"))
    p.add_argument("input",type=Path)
    a=p.parse_args()
    try:
        data=read_json(a.input)
        result=checkpoint(data) if a.command=="checkpoint" else capabilities(data) if a.command=="capabilities" else context_plan(data["items"],data["budget"])
        print(json_text(result),end="")
        return 0
    except (ValueError,KeyError,TypeError,OSError,OverflowError) as e:
        p.exit(2,"Adaptive operation blocked: "+str(e)+"\n")
if __name__=="__main__":
    raise SystemExit(main())
