"""Test comparator with Pod struct comparison."""

from structlint.comparator import StructComparator


def test_compare_pod():
    """Compare Pod struct between Go and Rust."""
    comparator = StructComparator()

    result = comparator.compare_struct(
        go_file="../k8s/staging/src/k8s.io/api/core/v1/types.go",
        rust_file="../taibai_api/src/core/v1/pod.rs",
        struct_name="Pod",
    )

    assert result is not None
    print(f"[PASS] Pod comparison completed")
    print(f"  Go fields: {len(result.go_struct.fields)}")
    print(f"  Rust fields: {len(result.rust_struct.fields) if result.rust_struct else 0}")

    # Count differences
    missing = [d for d in result.field_diffs if d.status == "missing_in_rust"]
    extra = [d for d in result.field_diffs if d.status == "extra_in_rust"]
    mismatch = [d for d in result.field_diffs if d.status == "type_mismatch"]
    matched = [d for d in result.field_diffs if d.status == "match"]

    print(f"  Matched: {len(matched)}")
    print(f"  Missing in Rust: {len(missing)}")
    print(f"  Extra in Rust: {len(extra)}")
    print(f"  Type mismatch: {len(mismatch)}")

    if missing:
        print("\n  Missing fields:")
        for d in missing:
            print(f"    - {d.go_field.name} ({d.go_field.json_name})")


def test_compare_pod_spec():
    """Compare PodSpec struct between Go and Rust."""
    comparator = StructComparator()

    result = comparator.compare_struct(
        go_file="../k8s/staging/src/k8s.io/api/core/v1/types.go",
        rust_file="../taibai_api/src/core/v1/pod.rs",
        struct_name="PodSpec",
    )

    assert result is not None
    print(f"\n[PASS] PodSpec comparison completed")
    print(f"  Go fields: {len(result.go_struct.fields)}")
    print(f"  Rust fields: {len(result.rust_struct.fields) if result.rust_struct else 0}")

    missing = [d for d in result.field_diffs if d.status == "missing_in_rust"]
    extra = [d for d in result.field_diffs if d.status == "extra_in_rust"]
    matched = [d for d in result.field_diffs if d.status == "match"]

    print(f"  Matched: {len(matched)}")
    print(f"  Missing in Rust: {len(missing)}")
    print(f"  Extra in Rust: {len(extra)}")

    if missing:
        print("\n  Missing fields in Rust:")
        for d in missing[:10]:  # Show first 10
            print(f"    - {d.go_field.name} ({d.go_field.json_name}): {d.go_field.type_str}")
        if len(missing) > 10:
            print(f"    ... and {len(missing) - 10} more")


def test_compare_container():
    """Compare Container struct between Go and Rust."""
    comparator = StructComparator()

    result = comparator.compare_struct(
        go_file="../k8s/staging/src/k8s.io/api/core/v1/types.go",
        rust_file="../taibai_api/src/core/v1/pod.rs",
        struct_name="Container",
    )

    assert result is not None
    print(f"\n[PASS] Container comparison completed")
    print(f"  Go fields: {len(result.go_struct.fields)}")
    print(f"  Rust fields: {len(result.rust_struct.fields) if result.rust_struct else 0}")

    missing = [d for d in result.field_diffs if d.status == "missing_in_rust"]
    matched = [d for d in result.field_diffs if d.status == "match"]

    print(f"  Matched: {len(matched)}")
    print(f"  Missing in Rust: {len(missing)}")

    if missing:
        print("\n  Missing fields in Rust:")
        for d in missing:
            print(f"    - {d.go_field.name} ({d.go_field.json_name}): {d.go_field.type_str}")


def test_naming_conversion():
    """Test naming conversion functions."""
    from structlint.naming import camel_to_snake, names_match

    # Test camel_to_snake
    assert camel_to_snake("NodeSelector") == "node_selector"
    assert camel_to_snake("DNSPolicy") == "dns_policy"
    assert camel_to_snake("TerminationGracePeriodSeconds") == "termination_grace_period_seconds"
    assert camel_to_snake("hostIPC") == "host_ipc"
    print("[PASS] camel_to_snake works correctly")

    # Test names_match
    assert names_match("NodeSelector", "node_selector")
    assert names_match("DNSPolicy", "dns_policy")
    assert names_match("Type", "type_")  # Rust keyword escaping
    print("[PASS] names_match works correctly")


def test_type_mapping():
    """Test type mapping functions."""
    from structlint.type_mapping import types_equivalent

    # Primitive types
    result = types_equivalent("string", "String")
    assert result.equivalent, result.message
    print("[PASS] string -> String mapping")

    result = types_equivalent("int64", "i64")
    assert result.equivalent, result.message
    print("[PASS] int64 -> i64 mapping")

    result = types_equivalent("bool", "bool")
    assert result.equivalent, result.message
    print("[PASS] bool -> bool mapping")

    # Array types
    result = types_equivalent(
        "Container", "Container",
        go_is_array=True, rust_is_vec=True
    )
    assert result.equivalent, result.message
    print("[PASS] []Container -> Vec<Container> mapping")


if __name__ == "__main__":
    test_naming_conversion()
    test_type_mapping()
    test_compare_pod()
    test_compare_pod_spec()
    test_compare_container()
    print("\n[PASS] All comparator tests passed!")
