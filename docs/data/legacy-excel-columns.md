# Legacy Excel column inventory

T002 companion to the [source audit and transformation rules](legacy-source-audit.md). Accepted on 2026-11-28 through your instruction to commit and push; institutional confirmations remain unresolved.

Source: `resources/BDD Recursos - Guia de carrer.xlsx`, worksheet `Respostes Formulari`, header row 1. This lists every column once in physical order. Headers are exact cell text apart from line breaks flattened for Markdown. No submission values are included.

Mappings describe candidate destinations, not public approval. Group-specific answer/detail fields must be interpreted together under the audit rules. Unknown values and conflicts produce diagnostics; no field supplies publication approval or a verified active state. Current-form question IDs in the audit are semantic cross-references, not workbook-provided IDs.

| Column | Exact exported header | Proposed routing / restriction |
| --- | --- | --- |
| `A` | Submission Date | Restricted submission-date provenance; not verification time |
| `B` | Qui truca | Private caller/contact metadata; exclude from public fields |
| `C` | Nom de l'entitat | Candidate name; reconcile original/revised values and identity conflicts |
| `D` | Carrer, Número i Pis | Candidate main address |
| `E` | No Label | Historical address-line-2; classify before mapping as directions |
| `F` | Ciutat | Historical address metadata; ambiguous labels, no automatic district/link mapping |
| `G` | Estat / Província | Main coordinate candidate; validate content and location |
| `H` | Codi Postal | Historical address metadata; ambiguous labels, no automatic district/link mapping |
| `I` | País | Historical address metadata; ambiguous labels, no automatic district/link mapping |
| `J` | Persona de contacte | Private caller/contact metadata; exclude from public fields |
| `K` | Correu electrònic de la persona de contacte | Private caller/contact metadata; exclude from public fields |
| `L` | Altres adreces | Additional-location notes; require explicit service/location assignment |
| `M` | Dormir | Candidate `sleep`: availability |
| `N` | Quin dies i horaris obriu? | Candidate `sleep`: schedule |
| `O` | Es obligatòria la derivació d'un assistent/a social? | Candidate `sleep`: referral requirement |
| `P` | Teniu llista d'espera? | Candidate `sleep`: waiting-list condition |
| `Q` | Cal demanar cita prèvia? | Candidate `sleep`: appointment answer |
| `R` | Com es demana cita prèvia? | Candidate `sleep`: appointment instructions |
| `S` | Hi ha servei específic per a dones? | Candidate `sleep`: women answer |
| `T` | Quins son els horaris del servei especific per a dones? | Candidate `sleep`: women schedule/details |
| `U` | Es pot accedir amb animal de companyia? | Candidate `sleep`: pet answer |
| `V` | Observacions (excepcionalitats durant l'estiu?) | Candidate `sleep`: observations |
| `W` | DESCANSAR | Candidate `day_rest`: availability; plain yes is not proof of direct access |
| `X` | Quin dies i horaris obriu? 2 | Candidate `day_rest`: schedule |
| `Y` | Cal demanar cita prèvia? 2 | Candidate `day_rest`: appointment answer |
| `Z` | Com es demana cita prèvia? 2 | Candidate `day_rest`: appointment instructions |
| `AA` | Hi ha servei específic per a dones? 2 | Candidate `day_rest`: women answer |
| `AB` | Quins son els horaris del servei especific per a dones? 2 | Candidate `day_rest`: women schedule/details |
| `AC` | Es pot accedir amb animal de companyia? 2 | Candidate `day_rest`: pet answer |
| `AD` | Observacions (excepcionalitats durant l'estiu?) 2 | Candidate `day_rest`: observations |
| `AE` | ALIMENTACIÓ | Candidate `food`: availability |
| `AF` | Es obligatòria la derivació d'un assistent/a social? 2 | Candidate `food`: referral requirement |
| `AG` | Quins àpats oferiu? Marca tantes opcions com consideris: | Candidate `food`: meal types; snack taxonomy gap |
| `AH` | Quins dies i horaris obriu? | Candidate `food`: schedule |
| `AI` | Quin tipus de  menjar oferiu? | Candidate `food`: food-type details |
| `AJ` | El menjar és per emportar o es pot menjar dins? | Candidate `food`: eat-in/takeaway details |
| `AK` | Cal demanar cita prèvia? 3 | Candidate `food`: appointment answer |
| `AL` | Com es demana cita prèvia? 3 | Candidate `food`: appointment instructions |
| `AM` | Es pot accedir amb animal de companyia? 3 | Candidate `food`: pet answer |
| `AN` | Observacions (excepcionalitats durant l'estiu?) 3 | Candidate `food`: observations |
| `AO` | HIGIENE | Candidate `hygiene`: availability |
| `AP` | Es obligatòria la derivació d'un assistent/a social? 3 | Candidate `hygiene`: referral requirement |
| `AQ` | Quin tipus de servei ofereixen? Marca tantes opcions com consideris: | Candidate `hygiene`: service types |
| `AR` | Quin dies i horaris obriu? 3 | Candidate `hygiene`: schedule |
| `AS` | Cal demanar cita prèvia? 4 | Candidate `hygiene`: appointment answer |
| `AT` | Com es demana cita prèvia? 4 | Candidate `hygiene`: appointment instructions |
| `AU` | Hi ha servei específic per a dones? 3 | Candidate `hygiene`: women answer |
| `AV` | En el cas que l'entitat tingui un espai específic per a dones, esmentar de quin servei es tracta i quins dies i horaris són | Candidate `hygiene`: women schedule/details |
| `AW` | Es pot accedir amb animal de companyia? 4 | Candidate `hygiene`: pet answer |
| `AX` | Observacions (excepcionalitats durant l'estiu?) 4 | Candidate `hygiene`: observations |
| `AY` | INSERCIÓ LABORAL | Candidate `employment`: availability |
| `AZ` | Es obligatòria la derivació d'un assistent/a social? 4 | Candidate `employment`: referral requirement |
| `BA` | Quin tipus de servei ofereixen? Marca tantes opcions com consideris: 2 | Candidate `employment`: service types; registry gaps |
| `BB` | Explica breument els serveis | Candidate `employment`: service description |
| `BC` | Per apuntar-se és necessari: | Candidate `employment`: registration/access prerequisites |
| `BD` | Quin dies i horaris obriu? 4 | Candidate `employment`: schedule |
| `BE` | Cal demanar cita prèvia? 5 | Candidate `employment`: appointment answer |
| `BF` | Com es demana cita prèvia? 5 | Candidate `employment`: appointment instructions |
| `BG` | Hi ha servei específic per a dones? 4 | Candidate `employment`: women answer |
| `BH` | En el cas que l'entitat tingui un espai específic per a dones, esmentar de quin servei es tracta i quins dies i horaris són 2 | Candidate `employment`: women schedule/details |
| `BI` | Es pot accedir amb animal de companyia? 5 | Candidate `employment`: pet answer |
| `BJ` | Observacions (excepcionalitats durant l'estiu?) 5 | Candidate `employment`: observations |
| `BK` | CONSIGNA | Candidate `storage`: availability |
| `BL` | Es obligatòria la derivació d'un assistent/a social? 5 | Candidate `storage`: referral requirement |
| `BM` | Aquí les persones poden deixar les seves coses... | Candidate `storage`: storage duration/correspondence types and conditions |
| `BN` | Quin dies i horaris obriu? 5 | Candidate `storage`: schedule |
| `BO` | Cal demanar cita prèvia? 6 | Candidate `storage`: appointment answer |
| `BP` | Com es demana cita prèvia? 6 | Candidate `storage`: appointment instructions |
| `BQ` | Es pot accedir amb animal de companyia? 6 | Candidate `storage`: pet answer |
| `BR` | Observacions (excepcionalitats durant l'estiu?) 6 | Candidate `storage`: observations |
| `BS` | ASSESSORAMENT | Candidate `advice`: availability |
| `BT` | Es obligatòria la derivació d'un assistent/a social? 6 | Candidate `advice`: referral requirement |
| `BU` | Quin tipus d'assessorament ofereixen? | Candidate `advice`: service types; registry gaps |
| `BV` | Quin dies i horaris obriu? 6 | Candidate `advice`: schedule |
| `BW` | Cal demanar cita prèvia? 7 | Candidate `advice`: appointment answer |
| `BX` | Com es demana cita prèvia? 7 | Candidate `advice`: appointment instructions |
| `BY` | Hi ha servei específic per a dones? 5 | Candidate `advice`: women answer |
| `BZ` | En el cas que l'entitat tingui assessorament específic per a dones, esmentar de quin es tracta i quins dies i horaris són | Candidate `advice`: women schedule/details |
| `CA` | Es pot accedir amb animal de companyia? 7 | Candidate `advice`: pet answer |
| `CB` | Observacions (excepcionalitats durant l'estiu?) 7 | Candidate `advice`: observations |
| `CC` | DROGODEPENDENCIA | Candidate `addiction_support`: availability |
| `CD` | Es obligatòria la derivació d'un assistent/a social? 7 | Candidate `addiction_support`: referral requirement |
| `CE` | Quin dies i horaris obriu? 7 | Candidate `addiction_support`: schedule |
| `CF` | Cal demanar cita prèvia? 8 | Candidate `addiction_support`: appointment answer |
| `CG` | Com es demana cita prèvia? 8 | Candidate `addiction_support`: appointment instructions |
| `CH` | Hi ha sala de venopunció i/o espai per consum per via inhalada? | Candidate `addiction_support`: consumption-space conditions |
| `CI` | Hi ha servei específic per a dones? 6 | Candidate `addiction_support`: women answer |
| `CJ` | En el cas que l'entitat tingui un espai específic per a dones, esmentar de quin servei es tracta i quins dies i horaris són 3 | Candidate `addiction_support`: women schedule/details |
| `CK` | Es pot accedir amb animal de companyia? 8 | Candidate `addiction_support`: pet answer |
| `CL` | Observacions (excepcionalitats durant l'estiu?) 8 | Candidate `addiction_support`: observations |
| `CM` | ALTRES | Candidate `other`: free-text service description; not a direct-access flag |
| `CN` | Quin dies i horaris obriu? 8 | Candidate `other`: schedule; exact duplicate header with healthcare DO |
| `CO` | Es obligatòria la derivació d'un assistent/a social? 8 | Candidate `other`: referral requirement |
| `CP` | Cal demanar cita prèvia? 9 | Candidate `other`: appointment answer; exact duplicate header with healthcare FF |
| `CQ` | Com es demana cita prèvia? 9 | Candidate `other`: appointment instructions |
| `CR` | Hi ha servei específic per a dones? 7 | Candidate `other`: women answer |
| `CS` | En el cas que l'entitat tingui un espai específic per a dones, esmentar de quin servei es tracta i quins dies i horaris són 4 | Candidate `other`: women schedule/details |
| `CT` | Es pot accedir amb animal de companyia? 9 | Candidate `other`: pet answer |
| `CU` | Observacions (excepcionalitats durant l'estiu?) 9 | Candidate `other`: observations |
| `CV` | INFORMACIO INTERNA - Si l'entitat és el SIS, SAIER o el CUESB, marca | Restricted Social Services classification hint; not approval or complete mandatory content |
| `CW` | Si l'entitat on truques és el SIS, SAIER o el CUESB, marca la casella | Restricted Social Services classification hint; not approval or complete mandatory content |
| `CX` | Quins són els horaris per accedir amb animal de companyia? (És important omplir aquest camp; si l'horari és el mateix que l'horari del servei genèric, copia'l igualment) | Candidate `sleep`: pet schedule |
| `CY` | Quins són els horaris per accedir amb animal de companyia? (És important omplir aquest camp; si l'horari és el mateix que l'horari del servei genèric, copia'l igualment) 2 | Candidate `day_rest`: pet schedule |
| `CZ` | Quins són els horaris per accedir amb animal de companyia? (És important omplir aquest camp; si l'horari és el mateix que l'horari del servei genèric, copia'l igualment) 3 | Candidate `food`: pet schedule |
| `DA` | Quins són els horaris per accedir amb animal de companyia? (És important omplir aquest camp; si l'horari és el mateix que l'horari del servei genèric, copia'l igualment) 4 | Candidate `hygiene`: pet schedule |
| `DB` | Quins són els horaris per accedir amb animal de companyia? (És important omplir aquest camp; si l'horari és el mateix que l'horari del servei genèric, copia'l igualment) 5 | Candidate `employment`: pet schedule |
| `DC` | Quins són els horaris per accedir amb animal de companyia? (És important omplir aquest camp; si l'horari és el mateix que l'horari del servei genèric, copia'l igualment) 6 | Candidate `storage`: pet schedule |
| `DD` | Quins són els horaris per accedir amb animal de companyia? (És important omplir aquest camp; si l'horari és el mateix que l'horari del servei genèric, copia'l igualment) 7 | Candidate `advice`: pet schedule |
| `DE` | Quins són els horaris per accedir amb animal de companyia? (És important omplir aquest camp; si l'horari és el mateix que l'horari del servei genèric, copia'l igualment) 8 | Candidate `addiction_support`: pet schedule |
| `DF` | L´entitat ofereix algun servei per garantir l'accés i l'atenció sanitària? | Candidate `healthcare`: availability |
| `DG` | Carrer i número | Candidate healthcare location 1: address |
| `DH` | Enllaç a Google Maps | Candidate healthcare location 1: historical address-line-2 / directions (slot 1 header conflicts with current form) |
| `DI` | Coordenades a Google Maps | Candidate healthcare location 1: coordinate candidate from city subfield |
| `DJ` | Coordenades al Google Maps 2 | Candidate healthcare location 1: alternate coordinate candidate from hidden state subfield |
| `DK` | Enllaç de Google Maps 2 | Candidate healthcare location 1: legacy Maps-link slot; validate actual value |
| `DL` | País 2 | Candidate healthcare location 1: country metadata; no direct canonical field |
| `DM` | És obligatòria la derivació d'un assistent/a social? 5 | Candidate `healthcare`: referral requirement; ignore misleading suffix 5 |
| `DN` | Quins són els horaris per accedir amb animal de companyia? (És important omplir aquest camp; si l'horari és el mateix que l'horari del servei genèric, copia'l igualment) 9 | Candidate `other`: pet schedule; belongs to Other, not healthcare |
| `DO` | Quin dies i horaris obriu? 8 | Candidate healthcare location 1: schedule |
| `DP` | Altres | Candidate healthcare location 1: observations |
| `DQ` | Carrer i número 2 | Candidate healthcare location 2: address |
| `DR` | Com arribar? 3 | Candidate healthcare location 2: historical address-line-2 / directions (slot 1 header conflicts with current form) |
| `DS` | Coordenades a Google Maps 2 | Candidate healthcare location 2: coordinate candidate from city subfield |
| `DT` | Coordenades al Google Maps 3 | Candidate healthcare location 2: alternate coordinate candidate from hidden state subfield |
| `DU` | Enllaç de Google Maps 3 | Candidate healthcare location 2: legacy Maps-link slot; validate actual value |
| `DV` | País 3 | Candidate healthcare location 2: country metadata; no direct canonical field |
| `DW` | Quin dies i horaris obriu? 9 | Candidate healthcare location 2: schedule |
| `DX` | Altres 2 | Candidate healthcare location 2: observations |
| `DY` | Carrer i número 3 | Candidate healthcare location 3: address |
| `DZ` | Com arribar? 4 | Candidate healthcare location 3: historical address-line-2 / directions (slot 1 header conflicts with current form) |
| `EA` | Coordenades a Google Maps 3 | Candidate healthcare location 3: coordinate candidate from city subfield |
| `EB` | Coordenades al Google Maps 4 | Candidate healthcare location 3: alternate coordinate candidate from hidden state subfield |
| `EC` | Enllaç de Google Maps 4 | Candidate healthcare location 3: legacy Maps-link slot; validate actual value |
| `ED` | País 4 | Candidate healthcare location 3: country metadata; no direct canonical field |
| `EE` | Quin dies i horaris obriu? 10 | Candidate healthcare location 3: schedule |
| `EF` | Altres 3 | Candidate healthcare location 3: observations |
| `EG` | Carrer i número 4 | Candidate healthcare location 4: address |
| `EH` | Com arribar? 5 | Candidate healthcare location 4: historical address-line-2 / directions (slot 1 header conflicts with current form) |
| `EI` | Coordenades a Google Maps 4 | Candidate healthcare location 4: coordinate candidate from city subfield |
| `EJ` | Coordenades al Google Maps 5 | Candidate healthcare location 4: alternate coordinate candidate from hidden state subfield |
| `EK` | Enllaç de Google Maps 5 | Candidate healthcare location 4: legacy Maps-link slot; validate actual value |
| `EL` | País 5 | Candidate healthcare location 4: country metadata; no direct canonical field |
| `EM` | Quin dies i horaris obriu? 11 | Candidate healthcare location 4: schedule |
| `EN` | Altres 4 | Candidate healthcare location 4: observations |
| `EO` | Carrer i número 5 | Candidate healthcare location 5: address |
| `EP` | Com arribar? 6 | Candidate healthcare location 5: historical address-line-2 / directions (slot 1 header conflicts with current form) |
| `EQ` | Coordenades a Google Maps 5 | Candidate healthcare location 5: coordinate candidate from city subfield |
| `ER` | Coordenades al Google Maps 6 | Candidate healthcare location 5: alternate coordinate candidate from hidden state subfield |
| `ES` | Enllaç de Google Maps 6 | Candidate healthcare location 5: legacy Maps-link slot; validate actual value |
| `ET` | País 6 | Candidate healthcare location 5: country metadata; no direct canonical field |
| `EU` | Quin dies i horaris obriu? 12 | Candidate healthcare location 5: schedule |
| `EV` | Altres 5 | Candidate healthcare location 5: observations |
| `EW` | Carrer i número 6 | Candidate healthcare location 6: address |
| `EX` | Com arribar? 7 | Candidate healthcare location 6: historical address-line-2 / directions (slot 1 header conflicts with current form) |
| `EY` | Coordenades a Google Maps 6 | Candidate healthcare location 6: coordinate candidate from city subfield |
| `EZ` | Coordenades al Google Maps 7 | Candidate healthcare location 6: alternate coordinate candidate from hidden state subfield |
| `FA` | Enllaç de Google Maps 7 | Candidate healthcare location 6: legacy Maps-link slot; validate actual value |
| `FB` | País 7 | Candidate healthcare location 6: country metadata; no direct canonical field |
| `FC` | Quin dies i horaris obriu? 13 | Candidate healthcare location 6: schedule |
| `FD` | Altres 6 | Candidate healthcare location 6: observations |
| `FE` | Cal que la persona tingui targeta sanitària per ser atesa? | Candidate `healthcare`: health-card access requirement |
| `FF` | Cal demanar cita prèvia? 9 | Candidate `healthcare`: appointment answer/instructions; exact duplicate header with Other CP |
| `FG` | Enllaç al Google Maps | Main standalone Maps-link candidate |
| `FH` | Enllaç al Google Maps 2 | Candidate healthcare location 1: standalone Maps-link candidate |
| `FI` | Enllaç al Google Maps 3 | Candidate healthcare location 2: standalone Maps-link candidate |
| `FJ` | Enllaç al Google Maps 4 | Candidate healthcare location 3: standalone Maps-link candidate |
| `FK` | Enllaç al Google Maps 5 | Candidate healthcare location 4: standalone Maps-link candidate |
| `FL` | Enllaç al Google Maps 6 | Candidate healthcare location 5: standalone Maps-link candidate |
| `FM` | Enllaç al Google Maps 7 | Candidate healthcare location 6: standalone Maps-link candidate |
| `FN` | Nom de l'entitat 2 | Candidate name; reconcile original/revised values and identity conflicts |
| `FO` | Submission ID | Restricted submission ID; TEXT formula cache stored as string; never a public resource ID |
| `FP` | Edit Link | Private edit link; HYPERLINK formula; never expose or follow |
