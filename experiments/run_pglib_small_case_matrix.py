import argparse

from pst_decomp.pglib_publication_benchmark import COMPARATOR_METHODS
from pst_decomp.pglib_small_case_matrix import (
    parse_integer_list,
    run_named_publication_matrix,
    write_named_publication_matrix,
)


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser()
    parser.add_argument("--case", choices=("case5", "case14", "case30"), required=True)
    parser.add_argument("--taps", required=True)
    parser.add_argument("--pst-count", type=int, default=1)
    parser.add_argument("--methods", default=",".join(COMPARATOR_METHODS))
    parser.add_argument("--max-spatial-nodes", type=int, default=31)
    parser.add_argument("--require-branching-certificate", action="store_true")
    parser.add_argument("--warm-up", action="store_true")
    return parser


def main() -> None:
    args = _parser().parse_args()
    methods = tuple(value.strip() for value in args.methods.split(",") if value.strip())
    result = run_named_publication_matrix(
        args.case,
        tap_values=parse_integer_list(args.taps),
        pst_count=args.pst_count,
        methods=methods,
        max_spatial_nodes=args.max_spatial_nodes,
        require_branching_certificate=args.require_branching_certificate,
    )
    if args.warm_up:
        print(f"{result.case}: {result.status}")
        return
    raw_path, report_path = write_named_publication_matrix(args.case, result)
    print(raw_path)
    print(report_path)


if __name__ == "__main__":
    main()
