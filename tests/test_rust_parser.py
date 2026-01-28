"""Test Rust parser with taibai_api Pod structures."""

from structlint.parsers import RustParser


def test_parse_pod_file():
    """Parse taibai_api/src/core/v1/pod.rs and verify results."""
    parser = RustParser()
    structs = parser.parse_file(
        "../taibai_api/src/core/v1/pod.rs"
    )
    struct_map = {s.name: s for s in structs}

    # Basic stats
    total_fields = sum(len(s.fields) for s in structs)
    assert len(structs) > 5, f"Expected 5+ structs, got {len(structs)}"
    assert total_fields > 30, f"Expected 30+ fields, got {total_fields}"

    # Verify Pod structure
    assert "Pod" in struct_map
    pod = struct_map["Pod"]
    field_names = [f.name for f in pod.fields]
    assert "type_meta" in field_names
    assert "metadata" in field_names
    assert "spec" in field_names
    assert "status" in field_names

    # Verify PodSpec
    assert "PodSpec" in struct_map
    pod_spec = struct_map["PodSpec"]
    assert len(pod_spec.fields) > 10
    spec_fields = {f.name: f for f in pod_spec.fields}

    # containers is Vec
    assert "containers" in spec_fields
    assert spec_fields["containers"].is_array is True

    # Optional field
    assert "restart_policy" in spec_fields
    assert spec_fields["restart_policy"].is_optional is True

    # Map field
    assert "node_selector" in spec_fields
    assert spec_fields["node_selector"].is_map is True

    # Verify Container
    assert "Container" in struct_map
    container = struct_map["Container"]
    container_fields = {f.name: f for f in container.fields}

    # name is required
    assert "name" in container_fields
    assert container_fields["name"].json_name == "name"

    # image is optional
    assert "image" in container_fields
    assert container_fields["image"].is_optional is True

    # command is Vec
    assert "command" in container_fields
    assert container_fields["command"].is_array is True

    print(f"[PASS] Parsed {len(structs)} structs, {total_fields} fields")
    print(f"[PASS] Pod: {len(pod.fields)} fields")
    print(f"[PASS] PodSpec: {len(pod_spec.fields)} fields")
    print(f"[PASS] Container: {len(container.fields)} fields")


def test_serde_attribute_parsing():
    """Test serde attribute parsing with various formats."""
    parser = RustParser()

    code = '''
use serde::{Deserialize, Serialize};

#[derive(Serialize, Deserialize, Clone, Debug)]
#[serde(rename_all = "camelCase")]
pub struct Example {
    /// A required field
    pub required: String,

    /// An optional field
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub optional: Option<String>,

    /// A skipped field
    #[serde(skip)]
    pub skipped: String,

    /// A renamed field
    #[serde(rename = "type")]
    pub type_: String,

    /// A Vec field
    #[serde(default, skip_serializing_if = "Vec::is_empty")]
    pub items: Vec<String>,

    /// A flattened field
    #[serde(flatten)]
    pub embedded: TypeMeta,
}
'''
    structs = parser.parse_code(code)
    assert len(structs) == 1

    fields = {f.name: f for f in structs[0].fields}

    # Required field - camelCase rename
    assert "required" in fields
    assert fields["required"].json_name == "required"
    assert fields["required"].is_optional is False

    # Optional field
    assert "optional" in fields
    assert fields["optional"].json_name == "optional"
    assert fields["optional"].is_optional is True

    # Skipped field should not appear
    assert "skipped" not in fields

    # Renamed field
    assert "type_" in fields
    assert fields["type_"].json_name == "type"

    # Vec field
    assert "items" in fields
    assert fields["items"].is_array is True
    assert fields["items"].is_optional is True  # has skip_serializing_if

    # Flattened field
    assert "embedded" in fields
    assert fields["embedded"].json_name == "embedded"

    print("[PASS] Serde attribute parsing works correctly")


def test_type_parsing():
    """Test Rust type string parsing."""
    parser = RustParser()

    code = '''
use serde::{Deserialize, Serialize};
use std::collections::BTreeMap;

#[derive(Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct Types {
    pub simple: String,
    pub optional: Option<i64>,
    pub vec: Vec<Container>,
    pub map: BTreeMap<String, String>,
    pub qualified: crate::core::v1::ObjectMeta,
    pub nested: Option<Vec<Container>>,
}
'''
    structs = parser.parse_code(code)
    fields = {f.name: f for f in structs[0].fields}

    assert fields["simple"].type_str == "String"
    assert fields["optional"].is_optional is True
    assert fields["vec"].is_array is True
    assert fields["vec"].inner_type == "Container"
    assert fields["map"].is_map is True
    assert fields["qualified"].type_str == "crate::core::v1::ObjectMeta"
    assert fields["nested"].is_optional is True
    assert fields["nested"].is_array is True

    print("[PASS] Type parsing works correctly")


if __name__ == "__main__":
    test_parse_pod_file()
    test_serde_attribute_parsing()
    test_type_parsing()
    print("\n[PASS] All tests passed!")
