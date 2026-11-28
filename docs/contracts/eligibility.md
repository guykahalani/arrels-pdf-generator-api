# Public guide eligibility

T008 adds the pure `eligible_guide_data` function in
[`app/domain/eligibility.py`](../../app/domain/eligibility.py). It accepts a
validated canonical `GuideDataset` and returns immutable `PublicGuideData` for
later filtering and document composition.

A resource must be active and published. Each included service must also be
active and published, with `directAccess` explicitly `true`. False and unknown
access are excluded. These rules apply to Social Services too. Resources with
no eligible services are removed; remaining resource/service order is preserved.

The projection copies only these fields, using explicit constructors at every
level:

| Object | Public fields |
| --- | --- |
| Dataset | `language`, `sourceUpdatedAt`, `resources` |
| Resource | `id`, `name`, `location`, `publicContact`, `services` |
| Location | `address`, `district`, `latitude`, `longitude`, `directions`, `googleMapsUrl` |
| Public contact | `phone`, `email`, `website` |
| Service | `id`, `category`, `types`, `name`, `schedule`, `accessConditions`, `observations`, `appointment`, `women`, `pets` |
| Appointment | `required`, `instructions` |
| Women | `dedicatedService`, `details`, `schedule` |
| Pets | `allowed`, `details`, `schedule` |

Publication/access flags, organization IDs, and source-only fields are omitted.
Nested source objects are copied into separate public models, so later source
fields cannot enter output through subclass serialization. Text, unknown public
values, appointment instructions, and women/pet details retain their supplied
meaning. The source dataset is unchanged; later mutations to it do not affect
the returned data.

The caller must supply publication assertions and public content through a
trusted approval workflow. Eligibility does not grant approval, accept raw
submissions/candidates, or detect private information incorrectly placed in an
allowed public text field. Import privacy and production content confirmation
remain T021/T029 work.

This result is an internal public projection, not a complete guide or a new
version of the wire contract. It can be empty. Run the separate
[mandatory-set check](mandatory-services.md) on canonical input before this
projection. Service/district filters (T010), geography checks, and document
composition remain separate stages. The mixed fixture yields six resources/twelve services
here; the narrower personalized selection stored in the fixtures applies only
after the later filtering stage.

From the activated development environment:

```sh
python -m pytest tests/test_eligibility.py -W error
```

Tests cover all 108 combinations of resource status, service status, and direct
access; mixed/full fixtures; public detail preservation; source independence;
private fields at every nesting level; and rejection of raw/candidate inputs.
