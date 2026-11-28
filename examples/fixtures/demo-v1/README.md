# Fictional guide fixtures — demo-v1

**T005: accepted on 2026-11-28 through your instruction to commit and push. All resource information is invented. Do not use these documents or coordinates to find services or advise people.** `published`, `active`, and access flags simulate upstream states; they are not Arrels approval. Every location name and address carries a fictional label. No workbook rows or private real-world contacts were copied.

These files exercise the accepted [schema 1.0 contract](../../../docs/contracts/schema-v1.md) and provide independent expected results for later eligibility, mandatory-policy, filtering, composition, and print tasks. T005 implements no selection engine, policy enforcement, map rendering, PDF, or HTTP endpoint.

## Inputs and expectations

| File | Purpose |
| --- | --- |
| [full-dataset.json](full-dataset.json) | 40 distinct fictional locations and 78 structurally valid, eligible simulated services; all ten district labels and eleven categories. Includes every demonstration mandatory pair. |
| [mixed-eligibility.json](mixed-eligibility.json) | Small targeted fixture with draft/pending/inactive resources, draft/pending/inactive/referral-only/unknown-access services, unrelated food/laundry at a matching location, and an unrelated shower at a mandatory location. |
| [missing-mandatory.json](missing-mandatory.json) | Ordinary location only: every mandatory pair is absent. |
| [incomplete-mandatory.json](incomplete-mandatory.json) | Only one mandatory pair is present. A count of at least one Social Services record must not pass the later policy. |
| [invalid-mandatory.json](invalid-mandatory.json) | All three role IDs exist, but one service is draft, one has unknown access, and one lacks required access conditions. Structurally valid; expected T009 policy failure. |
| [invalid-location.json](invalid-location.json) | Missing longitude: expected schema failure before rendering. |
| [invalid-schedule.json](invalid-schedule.json) | Missing service schedule: expected schema failure. |
| [private-field.json](private-field.json) | Unsupported `internalContact` field with an invented sentinel: expected rejection without echoing its value. Private metadata is not a canonical public field. |
| [mandatory-policy.json](mandatory-policy.json) | Fixture-only declaration of the `demo-v1` required `(resourceId, serviceId)` pairs and content fields from T001. It is not an API request parameter or production configuration. T009 implements runtime enforcement. |
| [scenarios.json](scenarios.json) | Thirteen scenario descriptors with explicit selection/error expectations, fixture references, filters, and options. This file is test metadata, not itself a canonical generation request. |

`sourceUpdatedAt` is fixed for reproducibility; it is not an assertion of real data recency. Contacts use `example.org`; no phone numbers or real navigation links are supplied. A few Catalan detail strings exercise source-text preservation under Spanish template labels.

## Key expected outcomes

All successful scenarios include these exact mandatory pairs regardless of filters:

- `demo-sis` / `social-sis` in the synthetic Eixample location.
- `demo-saier` / `social-saier` in the synthetic Les Corts location.
- `demo-cuesb` / `social-cuesb` in the synthetic Nou Barris location.

These roles are fictional examples of the T001 policy, not a resolution of the conflicting real Social Services lists identified in T002. All three sit outside the two personalized district labels.

| Scenario ID | Filters / intent | Expected ordinary services (plus the mandatory pairs) |
| --- | --- | --- |
| `full` | No filters | All services: 40 locations, 78 services total including the three mandatory services. |
| `empty-filters` | Explicit empty arrays | Same as `full`. |
| `personalized` | Shower OR luggage; Ciutat Vella OR Sant Martí | `demo-a`: `shower`, `luggage`; `demo-c`: `luggage`, `shower`. Five locations / seven services including Social Services. `demo-b` is excluded by district, and `demo-a/lunch` is excluded by type. |
| `mixed-eligibility` | Same personalized filters against restricted input | Same seven selected services; omit restricted records, unrelated services, and the unrelated shower at `demo-sis`. |
| `no-matches` | Showers in Les Corts | No ordinary matches; only mandatory services remain. Require the notice that no matching services were found in the supplied published dataset. |
| `long-content` | Legal advice in Sants-Montjuïc | `demo-03/legal-long`, preserving all 24 paragraphs and the final sentinel line; also `demo-13`, `demo-23`, and `demo-33` / `service-2`, which meet the same filters. |
| `category-or-type` | Hygiene category OR luggage/lunch types, in Ciutat Vella | `demo-a`: `shower`, `lunch`, `luggage`, `unrelated-laundry`; restricted services still excluded. |

The six other scenarios are the three policy failures and three schema failures named in the file table. Missing/invalid mandatory input expects `MISSING_SOCIAL_SERVICES` from T009, even where the schema accepts the record. Invalid schema inputs expect `INVALID_REQUEST` and explicit field paths/codes from T004.

T010 corrects the original `long-content` oracle: the unchanged input also has `legal_advice` in `sants_montjuic` at `demo-13`, `demo-23`, and `demo-33`. Those three services must be selected alongside `demo-03/legal-long`; the original expectation omitted them. Dataset facts and filter semantics are unchanged.

`expected.serviceIdsByResource` enumerates the selection oracle; resource keys and array order do **not** prescribe rendering order or map numbers. Multiple selected services at a single resource must later share a marker; separate locations of the same organization remain separate map locations. No oracle is generated by the future filtering implementation. The full/empty-filter oracle inventories the entire eligible fictional dataset; the targeted expectations were authored explicitly.

## Map and pagination stress coverage

Coordinates were hand-authored as synthetic Barcelona-area points. T007's accepted [geography audit](../../../docs/geography/README.md) checked all forty locations against the bundled official district polygons: all match their intended labels, with no fixture changes. This is geometric consistency, not confirmation of real service positions. No authoritative geography or licensed basemap is supplied by the fixtures themselves; those are separate versioned geography assets.

`demo-a` and `demo-01` have distinct fictional addresses at nearby coordinates. `demo-b` is also near the mandatory `demo-sis` point. These exercise marker overlap handling; there are no intentional identical-coordinate duplicate locations. `demo-01` and `demo-02` share an organization ID and have different physical addresses/points. Mandatory locations span a wider synthetic area to exercise map bounds/insets.

`demo-03/legal-long` contains more than 5,000 characters across 24 paragraphs and ends with `FIN DEL TEXTO FICTICIO — CONSERVAR ESTA ÚLTIMA LÍNEA.` The future renderer must preserve the end of this text, not shrink/truncate it to satisfy a page count. Appointment, women-specific, pet-access, and public-contact examples exercise practical detail retention. Unknown pet access is distinct from unknown service direct access.

## Review and use

From the repository root with the development environment active:

```sh
python -m scripts.demo_fixtures --list
python -m scripts.demo_fixtures --check
python -m scripts.demo_fixtures full --output outputs/full-request.json
python -m scripts.demo_fixtures personalized --output outputs/personalized-request.json
python -m pytest -W error
```

The materializer only combines a selected dataset with its explicit request filters/options; it does not filter or approve records. `--check` verifies all thirteen **schema** outcomes, including that the three policy-failure cases remain schema-valid. T010's `tests/test_filtering.py` separately verifies all thirteen outcomes through schema validation, mandatory validation, eligibility, and actual selection. The output is a complete canonical request payload (or intentionally invalid payload for a failure case), ready for domain/API work. `outputs/` is ignored.

T008–T010 tests load requests via `scripts.demo_fixtures.load_request(id)` and compare actual domain results with the stored oracle. T006's isolated map/PDF experiment uses explicit expected location sets; production composition and rendering integration remain later work. Intentional fixture changes should update the manifest, this review table, and affected checks together. T005 acceptance covers fictional development inputs and expectations; institutional confirmations remain unresolved.
