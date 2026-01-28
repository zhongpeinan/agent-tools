"""Test checkers with Pod struct."""

from structlint.parsers import GoParser, RustParser
from structlint.checkers import (
    CompletenessChecker,
    TypeChecker,
    JsonNameChecker,
    OptionalityChecker,
    Severity,
    run_all_checks,
)


def load_structs():
    """Load Pod struct from Go and Rust files."""
    go_parser = GoParser()
    rust_parser = RustParser()

    go_structs = go_parser.parse_file(
        "../k8s/staging/src/k8s.io/api/core/v1/types.go"
    )
    rust_structs = rust_parser.parse_file(
        "../taibai_api/src/core/v1/pod.rs"
    )

    go_map = {s.name: s for s in go_structs}
    rust_map = {s.name: s for s in rust_structs}

    return go_map, rust_map


def test_completeness_checker():
    """Test CompletenessChecker on Pod."""
    go_map, rust_map = load_structs()
    checker = CompletenessChecker()

    print("=== Completeness Check: Pod ===")
    result = checker.check(go_map["Pod"], rust_map["Pod"])
    print(f"Errors: {result.error_count}, Warnings: {result.warning_count}")
    for issue in result.issues:
        print(f"  [{issue.severity.value}] {issue.message}")
    print()

    print("=== Completeness Check: PodSpec ===")
    result = checker.check(go_map["PodSpec"], rust_map["PodSpec"])
    print(f"Errors: {result.error_count}, Warnings: {result.warning_count}")
    for issue in result.issues:
        print(f"  [{issue.severity.value}] {issue.message}")
        if issue.suggestion:
            print(f"      Suggestion: {issue.suggestion[:60]}...")
    print()


def test_type_checker():
    """Test TypeChecker on Pod."""
    go_map, rust_map = load_structs()
    checker = TypeChecker()

    print("=== Type Check: Pod ===")
    result = checker.check(go_map["Pod"], rust_map["Pod"])
    print(f"Errors: {result.error_count}, Warnings: {result.warning_count}")
    for issue in result.issues:
        print(f"  [{issue.severity.value}] {issue.message}")
    print()


def test_json_name_checker():
    """Test JsonNameChecker on Pod."""
    go_map, rust_map = load_structs()
    checker = JsonNameChecker()

    print("=== JSON Name Check: Pod ===")
    result = checker.check(go_map["Pod"], rust_map["Pod"])
    print(f"Errors: {result.error_count}, Warnings: {result.warning_count}")
    for issue in result.issues:
        print(f"  [{issue.severity.value}] {issue.message}")
    print()


def test_optionality_checker():
    """Test OptionalityChecker on Pod."""
    go_map, rust_map = load_structs()
    checker = OptionalityChecker()

    print("=== Optionality Check: Pod ===")
    result = checker.check(go_map["Pod"], rust_map["Pod"])
    print(f"Errors: {result.error_count}, Warnings: {result.warning_count}")
    for issue in result.issues:
        print(f"  [{issue.severity.value}] {issue.message}")
    print()


def test_run_all_checks():
    """Test running all checkers together."""
    go_map, rust_map = load_structs()

    print("=== All Checks: Container ===")
    results = run_all_checks(go_map["Container"], rust_map["Container"])

    total_errors = sum(r.error_count for r in results)
    total_warnings = sum(r.warning_count for r in results)
    print(f"Total: {total_errors} errors, {total_warnings} warnings")
    print()

    for result in results:
        if result.issues:
            print(f"[{result.checker_name}]")
            for issue in result.issues:
                print(f"  [{issue.severity.value}] {issue.message}")
            print()


if __name__ == "__main__":
    test_completeness_checker()
    test_type_checker()
    test_json_name_checker()
    test_optionality_checker()
    test_run_all_checks()
    print("[PASS] All checker tests completed!")
