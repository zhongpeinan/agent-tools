"""Test Go parser with Kubernetes Pod structures."""

from structlint.parsers import GoParser


def test_parse_core_v1_types():
    """Parse k8s core/v1/types.go and verify results."""
    parser = GoParser()
    structs = parser.parse_file(
        "../k8s/staging/src/k8s.io/api/core/v1/types.go"
    )
    struct_map = {s.name: s for s in structs}

    # Basic stats
    total_fields = sum(len(s.fields) for s in structs)
    assert len(structs) > 200, f"Expected 200+ structs, got {len(structs)}"
    assert total_fields > 900, f"Expected 900+ fields, got {total_fields}"

    # Verify Pod structure
    assert "Pod" in struct_map
    pod = struct_map["Pod"]
    assert len(pod.fields) == 4
    field_names = [f.name for f in pod.fields]
    assert "TypeMeta" in field_names
    assert "ObjectMeta" in field_names
    assert "Spec" in field_names
    assert "Status" in field_names

    # Verify PodSpec
    assert "PodSpec" in struct_map
    pod_spec = struct_map["PodSpec"]
    assert len(pod_spec.fields) > 30
    spec_fields = {f.name: f for f in pod_spec.fields}

    # Containers is required (no omitempty)
    assert "Containers" in spec_fields
    assert spec_fields["Containers"].is_array is True
    assert spec_fields["Containers"].is_optional is False

    # Volumes is optional
    assert "Volumes" in spec_fields
    assert spec_fields["Volumes"].is_array is True
    assert spec_fields["Volumes"].is_optional is True

    # Pointer field
    assert "TerminationGracePeriodSeconds" in spec_fields
    assert spec_fields["TerminationGracePeriodSeconds"].is_pointer is True
    assert spec_fields["TerminationGracePeriodSeconds"].is_optional is True

    # Map field
    assert "NodeSelector" in spec_fields
    assert spec_fields["NodeSelector"].is_map is True

    # Verify Container
    assert "Container" in struct_map
    container = struct_map["Container"]
    container_fields = {f.name: f for f in container.fields}

    # Name is required
    assert "Name" in container_fields
    assert container_fields["Name"].is_optional is False
    assert container_fields["Name"].json_name == "name"

    # Image is optional
    assert "Image" in container_fields
    assert container_fields["Image"].is_optional is True

    # Ports is array
    assert "Ports" in container_fields
    assert container_fields["Ports"].is_array is True

    print(f"[PASS] Parsed {len(structs)} structs, {total_fields} fields")
    print(f"[PASS] Pod: {len(pod.fields)} fields")
    print(f"[PASS] PodSpec: {len(pod_spec.fields)} fields")
    print(f"[PASS] Container: {len(container.fields)} fields")


def test_json_tag_parsing():
    """Test JSON tag parsing with various formats."""
    parser = GoParser()

    code = '''
package test

type Example struct {
    Required    string   `json:"required"`
    Optional    string   `json:"optional,omitempty"`
    Skipped     string   `json:"-"`
    Pointer     *int64   `json:"pointer,omitempty"`
    Array       []string `json:"array,omitempty"`
    Embedded    `json:",inline"`
}
'''
    structs = parser.parse_code(code)
    assert len(structs) == 1

    fields = {f.name: f for f in structs[0].fields}

    assert "Required" in fields
    assert fields["Required"].json_name == "required"
    assert fields["Required"].is_optional is False

    assert "Optional" in fields
    assert fields["Optional"].json_name == "optional"
    assert fields["Optional"].is_optional is True

    # Skipped field should not appear
    assert "Skipped" not in fields

    assert "Pointer" in fields
    assert fields["Pointer"].is_pointer is True
    assert fields["Pointer"].is_optional is True

    assert "Array" in fields
    assert fields["Array"].is_array is True

    print("[PASS] JSON tag parsing works correctly")


def test_type_parsing():
    """Test Go type string parsing."""
    parser = GoParser()

    code = '''
package test

type Types struct {
    Simple      string
    Pointer     *int64
    Slice       []Container
    FixedArray  [3]byte
    Map         map[string]string
    Qualified   metav1.ObjectMeta
    NestedPtr   *[]Container
}
'''
    structs = parser.parse_code(code)
    fields = {f.name: f for f in structs[0].fields}

    assert fields["Simple"].type_str == "string"
    assert fields["Pointer"].is_pointer is True
    assert fields["Slice"].is_array is True
    assert fields["Slice"].inner_type == "Container"
    assert fields["FixedArray"].is_array is True
    assert fields["Map"].is_map is True
    assert fields["Qualified"].type_str == "metav1.ObjectMeta"
    assert fields["NestedPtr"].is_pointer is True
    assert fields["NestedPtr"].is_array is True

    print("[PASS] Type parsing works correctly")


if __name__ == "__main__":
    test_parse_core_v1_types()
    test_json_tag_parsing()
    test_type_parsing()
    print("\n[PASS] All tests passed!")
