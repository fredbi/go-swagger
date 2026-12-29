# Builds one spec per construct, each with the same hierarchy, and a Go round-trip check per construct.
import json, os, sys
out = sys.argv[1]
H = {
  "Animal": {"type": "object", "discriminator": "kind", "required": ["kind"],
             "properties": {"kind": {"type": "string"}, "name": {"type": "string"}}},
  "Mammal": {"discriminator": "kind", "allOf": [{"$ref": "#/definitions/Animal"},
             {"type": "object", "properties": {"legs": {"type": "integer"}}}]},
  "Dog": {"allOf": [{"$ref": "#/definitions/Mammal"}, {"type": "object", "properties": {"bark": {"type": "string"}}}]},
  "Cat": {"allOf": [{"$ref": "#/definitions/Animal"}, {"type": "object", "properties": {"meow": {"type": "string"}}}]},
}
A = {"$ref": "#/definitions/Animal"}
M = {"$ref": "#/definitions/Mammal"}
DOG = {"kind": "Dog", "name": "rex", "legs": 4, "bark": "woof"}
def arr(x): return {"type": "array", "items": x}
def mp(x): return {"type": "object", "additionalProperties": x}
def obj(**props): return {"type": "object", "properties": props}

# name: (extra definitions, owner type, payload, mode) ; mode "struct" = json.Unmarshal into the owner
C = {
 "value":            ({"O": obj(a=A)}, "O", {"a": DOG}),
 "value_required":   ({"O": dict(obj(a=A), required=["a"])}, "O", {"a": DOG}),
 "value_nullable":   ({"O": obj(a=dict(A, **{"x-nullable": True}))}, "O", {"a": DOG}),
 "intermediate_val": ({"O": obj(a=M)}, "O", {"a": DOG}),
 "leaf_value":       ({"O": obj(a={"$ref": "#/definitions/Dog"})}, "O", {"a": DOG}),
 "array":            ({"O": obj(a=arr(A))}, "O", {"a": [DOG]}),
 "map":              ({"O": obj(a=mp(A))}, "O", {"a": {"k": DOG}}),
 "map_of_arrays":    ({"O": obj(a=mp(arr(A)))}, "O", {"a": {"k": [DOG]}}),
 "array_of_maps":    ({"O": obj(a=arr(mp(A)))}, "O", {"a": [{"k": DOG}]}),
 "array_of_arrays":  ({"O": obj(a=arr(arr(A)))}, "O", {"a": [[DOG]]}),
 "named_array":      ({"O": arr(A)}, "O", [DOG]),
 "named_map":        ({"O": mp(A)}, "O", {"k": DOG}),
 "named_map_arrays": ({"O": mp(arr(A))}, "O", {"k": [DOG]}),
 "props_and_addl":   ({"O": dict(obj(n={"type": "string"}), additionalProperties=A)}, "O", {"n": "x", "k": DOG}),
 "tuple":            ({"O": {"type": "array", "items": [A, {"type": "string"}]}}, "O", [DOG, "s"]),
 "tuple_addl_items": ({"O": {"type": "array", "items": [{"type": "string"}], "additionalItems": A}}, "O", ["s", DOG]),
 "tuple_property":   ({"O": obj(t={"type": "array", "items": [A, {"type": "string"}]})}, "O", {"t": [DOG, "s"]}),
 "alias_of_root":    ({"O": A}, "O", DOG),
 "anon_allof_value": ({"O": {"allOf": [obj(x={"type": "string"}), obj(a=A)]}}, "O", {"x": "y", "a": DOG}),
 "anon_allof_map":   ({"O": {"allOf": [obj(x={"type": "string"}), obj(a=mp(A))]}}, "O", {"x": "y", "a": {"k": DOG}}),
 "named_allof_value":({"P": obj(x={"type": "string"}), "Q": obj(a=A), "O": {"allOf": [{"$ref": "#/definitions/P"}, {"$ref": "#/definitions/Q"}]}}, "O", {"x": "y", "a": DOG}),
 "leaf_inherits_val":({"Animal2": {"type": "object", "discriminator": "kind", "required": ["kind"], "properties": {"kind": {"type": "string"}, "friend": A, "pack": mp(A), "line": arr(A)}},
                       "O": {"allOf": [{"$ref": "#/definitions/Animal2"}, obj(z={"type": "string"})]}}, "Animal2",
                      {"kind": "O", "z": "q", "friend": DOG, "pack": {"k": DOG}, "line": [DOG]}),
 "root_addl_props":  ({"Animal2": {"type": "object", "discriminator": "kind", "required": ["kind"], "properties": {"kind": {"type": "string"}}, "additionalProperties": {"type": "string"}},
                       "O": {"allOf": [{"$ref": "#/definitions/Animal2"}, obj(z={"type": "string"})]}}, "Animal2", {"kind": "O", "z": "q", "extra": "e"}),
 "leaf_addl_props":  ({"O": {"allOf": [A, dict(obj(z={"type": "string"}), additionalProperties={"type": "string"})]}}, "Animal", {"kind": "O", "z": "q", "extra": "e"}),
 "root_own_value":   ({}, "Animal", {"kind": "Animal", "name": "generic"}),
 "inter_own_value":  ({}, "Animal", {"kind": "Mammal", "name": "generic", "legs": 2}),
 "root_composed":    ({"P": obj(x={"type": "string"}), "Animal2": {"discriminator": "kind", "required": ["kind"], "allOf": [{"$ref": "#/definitions/P"}, obj(kind={"type": "string"})]},
                       "O": {"allOf": [{"$ref": "#/definitions/Animal2"}, obj(z={"type": "string"})]}}, "Animal2", {"kind": "O", "x": "y", "z": "q"}),
 "compose_leaf_541": ({"Lion": {"allOf": [{"$ref": "#/definitions/Cat"}, obj(mane={"type": "boolean"})]}}, "Lion", {"kind": "Cat", "meow": "m", "mane": True}),
}
if os.environ.get("TWO_LEVEL"):
    del H["Mammal"]
    H["Dog"] = {"allOf": [{"$ref": "#/definitions/Animal"}, obj(legs={"type": "integer"}, bark={"type": "string"})]}
    M = A
    C = {k: v for k, v in C.items() if k not in ("intermediate_val", "inter_own_value")}
for name, (defs, owner, payload) in C.items():
    d = os.path.join(out, name)
    os.makedirs(d, exist_ok=True)
    spec = {"swagger": "2.0", "info": {"title": name, "version": "1"}, "paths": {}, "definitions": dict(H, **defs)}
    json.dump(spec, open(os.path.join(d, "spec.json"), "w"), indent=1)
    json.dump({"owner": owner, "payload": payload}, open(os.path.join(d, "case.json"), "w"))
print(" ".join(C))
