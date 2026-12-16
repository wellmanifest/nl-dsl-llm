# System One decision v2

The canonical [schema](../schemas/system-one-decision-v2.schema.json) describes a recommendation. Consumers MUST validate the full record, finite numeric values and exact URI membership in the current host catalog. A proposal carries one selected URI and a risk score. A blocked, unsupported or incomplete request carries a reason and no URI. An explicit denial MUST survive translation. All four outcomes carry `execution_allowed=false`.

A controller compiles a proposal separately into a typed semantic plan. It rechecks contract digest, concrete arguments, scope and current authority before dispatch. Credentials, chat text and grant material stay outside decisions. Neither model confidence nor successful validation grants authority.

## Migration

Choose the source profile from trusted configuration. Two historical v1 schemas share a discriminator. The [reference converter](../standard/decision_v2.py) pins each supported schema by SHA-256, validates typed answers, offered choices and distributions, then emits v2. Pass the URI profile's local schema path explicitly for URI records. Supply the catalog separately. Reject unknown revisions, incomplete records and contradictions. Retain the original receipt separately if audit retention requires it. Do not recover state from a lossy projection.

The optional Python reference adapter requires jsonschema 4 with Draft 2020-12 support. Deterministic planners can emit v2 directly without inventing model telemetry.
