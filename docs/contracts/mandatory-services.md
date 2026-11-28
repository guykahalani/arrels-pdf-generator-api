# Complete mandatory Social Services validation

T009 adds [`validate_mandatory_services`](../../app/domain/mandatory.py). Call it
after canonical schema validation, before eligibility projection and selection:

```python
from app.core.mandatory_policy import DEMO_MANDATORY_POLICY
from app.domain.eligibility import eligible_guide_data
from app.domain.mandatory import validate_mandatory_services
from app.domain.validation import validate_generation_request

request = validate_generation_request(payload)
validate_mandatory_services(request.dataset, DEMO_MANDATORY_POLICY)
public_data = eligible_guide_data(request.dataset)
```

The policy argument is required and comes from trusted server configuration.
The validator has no default policy, production fallback, data lookup, or request
override. The demo constant must be selected explicitly by demonstration code.
HTTP generation and deployment wiring remain subsequent tasks.

[`DEMO_MANDATORY_POLICY`](../../app/core/mandatory_policy.py) implements the
accepted `demo-v1` declaration independently of the fixture files:

| Resource ID | Required service ID |
| --- | --- |
| `demo-sis` | `social-sis` |
| `demo-saier` | `social-saier` |
| `demo-cuesb` | `social-cuesb` |

Every pair must exist under its configured resource, belong to `social_services`,
and meet T008's active/published/direct-access rules. Resource name, address,
district, coordinates, service schedule, and access conditions are required.
Most are already mandatory in the canonical schema; access conditions are
optional for ordinary services but mandatory for these pairs. Public text is
preserved and must come from the trusted approval workflow.

The internal immutable policy model requires a version ID, nonempty unique
pairs, and nonempty unique required-field lists with supported public paths.
It is separate from the generation request and versioned wire schemas. Other
confirmed server policies can be supplied explicitly; production policy and
approval remain T029 work. The demonstration list makes no claim about the
real mandatory set or actual direct-access eligibility.

Success returns `None` and leaves the dataset unchanged. Additional Social
Services are permitted and remain available to later selection. Pre-filtered
snapshots follow the same policy as full snapshots. A single matching record,
matching names, or a required service placed under another resource cannot
satisfy the complete set.

Failure raises `MissingSocialServices` with:

- `response`: the existing safe error envelope, with code
  `MISSING_SOCIAL_SERVICES` and actionable JSON-pointer issues. Future HTTP
  integration should return this as a 422 failure and produce no partial PDF.
- `missing_pairs`: required pairs whose resource or service is absent.
- `invalid_pairs`: present pairs failing eligibility, category, or required
  public content checks.

All failures are collected in configured pair order. Messages identify trusted
policy IDs and corrective actions; they omit supplied record text and private
metadata. Field paths refer to the original request, such as
`/dataset/resources/0/services/0/accessConditions`. Schema failures continue to
use `INVALID_REQUEST` before this stage. Coordinate/district agreement and map
coverage still belong to geography validation; this check does not infer facts,
grant publication approval, or fetch missing records.

Review with `python -m pytest tests/test_mandatory.py -W error`. Tests compare the
runtime policy to the independent fixture declaration, verify all three stored
failure scenarios, and cover explicit policy configuration, pre-filtered input,
eligibility/category/content failures, exact pair identity, safe diagnostics,
additional Social Services, and source preservation.
