# Service and district selection

T010 implements pure service-level filtering in
[`app/domain/filtering.py`](../../app/domain/filtering.py). For canonical input,
use the combined domain entry point with an explicit server-owned policy:

```python
from app.core.mandatory_policy import DEMO_MANDATORY_POLICY
from app.domain.filtering import select_guide_data
from app.domain.validation import validate_generation_request

request = validate_generation_request(payload)
selection = select_guide_data(request.dataset, request.filters, DEMO_MANDATORY_POLICY)
public_data = selection.data
```

`select_guide_data` first enforces T009's complete mandatory set on the canonical
snapshot, then applies T008 eligibility/public-field projection, then filters.
Missing, unpublished, inactive, referral-only, or incomplete mandatory records
therefore fail before selection can hide them. The policy has no implicit
demonstration fallback. This is a domain entry point; HTTP wiring remains later
work.

For an ordinary eligible service, selection requires:

```text
(no category/type filters OR category matches OR any service type matches)
AND
(no district filter OR resource district matches)
```

Values within each list use OR. Categories and service types are alternatives
within one service criterion: specifying only `serviceTypes: ["shower"]` does
not select all hygiene services. Omitted filters become empty lists through the
request contract. A dimension with no values imposes no restriction.

Every eligible `social_services` service bypasses both criteria, including
eligible additional Social Services beyond the configured mandatory set.
Unrelated services at the same resource receive ordinary filtering. A resource
survives only if at least one of its services survives; its other services are
removed. Selected resource/service order and approved details are preserved.
Filtering uses canonical district labels; geographic agreement remains a
separate prerequisite.

The frozen `GuideSelection` contains:

- `data`: immutable public guide data containing only selected services.
- `ordinary_service_count`: selected services outside `social_services`.
- `no_ordinary_matches`: true when that count is zero, even when Social Services
  remain. T011 consumes this signal to compose the notice that no matching
  services were found in the supplied published dataset.

The result describes only the supplied snapshot. It does not infer availability
elsewhere or retrieve omitted records. Map numbering, document ordering,
sections, summary labels, and notice text belong to T011 and rendering tasks.

The independently testable `filter_eligible_data(public_data, filters)` helper
accepts T008's public projection and validated `GuideFilters`. It performs only
selection; callers using that helper directly must enforce mandatory policy
before projection. Source objects and filter lists are unchanged. Immutable
public detail objects can be shared safely between input and output.

Review with `python -m pytest tests/test_filtering.py -W error`. The tests check
all thirteen fixture scenarios across schema/policy/selection stages, the
category/type/district truth table, empty dimensions, multiple alternatives,
secondary service types, additional Social Services, unchanged public details,
stable input order, and no-match signaling. The personalized fixture yields five
resources/seven services: three mandatory services and four ordinary services.

During T010 validation, the original `long-content` selection expectation was
found to omit three matching services. `demo-13/service-2`, `demo-23/service-2`,
and `demo-33/service-2` each have `legal_advice` in `sants_montjuic`, just like
`demo-03/legal-long`. The stored oracle and fixture guide now explicitly include
them. Input facts and filter rules were unchanged.
