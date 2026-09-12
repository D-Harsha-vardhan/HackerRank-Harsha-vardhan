# Dataset audit

Scope: the 25 files under `dataset/` at audit time: nine CSV tables and 16 PNG assets. No prediction or solution code was created or changed.

## Conventions

CSV files are text, so their physical on-disk type is string. The types below are conservative logical types inferred from the populated values: `string`, `integer`, `decimal`, `date` (`YYYY-MM-DD`), `datetime_utc` (ISO-8601 `Z`), and `boolean` (`true`/`false`). A `?` means blank values occur.

## Table inventory and samples

### `exchange_rates.csv`

- Rows: **134**
- Columns / logical dtypes: `rate_date: date`, `from_currency: string`, `to_currency: string`, `rate: decimal`

| rate_date | from_currency | to_currency | rate |
|---|---|---|---:|
| 2023-10-15 | EUR | ZAR | 20 |
| 2023-10-15 | USD | EUR | 0.92 |
| 2023-10-15 | USD | IDR | 15833.33 |

### `financial_events.csv`

- Rows: **25,342**
- Columns / logical dtypes: `event_id: string`, `user_id: string`, `event_type: string`, `description: string`, `category: string`, `direction: string`, `amount: decimal?`, `currency: string`, `event_date: date`, `settlement_date: date?`, `status: string`, `linked_event_id: string?`, `flexibility: string`, `minimum_allowed_amount: decimal?`

| event_id | user_id | event_type | description | category | direction | amount | currency | event_date | settlement_date | status | linked_event_id | flexibility | minimum_allowed_amount |
|---|---|---|---|---|---|---:|---|---|---|---|---|---|---:|
| event_01 | user_01 | expense | Apartment rent transfer | rent | debit | 5148 | ZAR | 2023-10-02 | 2023-10-02 | settled |  | fixed |  |
| event_02 | user_01 | expense | Household utility payment | utilities | debit | 1475.46 | ZAR | 2023-10-06 | 2023-10-06 | settled |  | fixed |  |
| event_03 | user_01 | expense | Professional training fee | education | debit | 1821.6 | ZAR | 2023-10-08 | 2023-10-08 | settled |  | fixed |  |

### `financial_profiles.csv`

- Rows: **275**
- Columns / logical dtypes: `user_id: string`, `home_currency: string`, `current_available_balance: decimal`, `minimum_balance_to_keep: decimal`, `financial_priorities: string`, `expense_categories_to_protect: string`, `expense_categories_user_is_willing_to_reduce: string?`, `expense_categories_user_is_willing_to_stop: string?`, `payment_methods_user_will_consider: string`, `max_installment_months: integer?`

| user_id | home_currency | current_available_balance | minimum_balance_to_keep | financial_priorities | expense_categories_to_protect | expense_categories_user_is_willing_to_reduce | expense_categories_user_is_willing_to_stop | payment_methods_user_will_consider | max_installment_months |
|---|---|---:|---:|---|---|---|---|---|---:|
| user_01 | ZAR | 58481.1 | 18000 | education\|debt_repayment | rent\|education\|groceries\|debt_repayment | dining | delivery_membership | full_payment |  |
| user_02 | IDR | 60383889.2 | 29158400 | education\|family_support | housing\|utilities\|education | entertainment | cloud_storage | partial_payment\|installments | 7 |
| user_03 | IDR | 5810300 | 2668700 | retirement_investment\|emergency_savings | rent\|utilities\|groceries | streaming\|shopping | streaming\|cloud_storage | full_payment\|partial_payment\|installments | 2 |

### `images.csv`

- Rows: **16**
- Columns / logical dtypes: `image_id: string`, `user_id: string`, `request_id: string?`, `related_event_id: string?`

| image_id | user_id | request_id | related_event_id |
|---|---|---|---|
| image_01 | user_03 | request_03 | event_253 |
| image_02 | user_16 | request_16 | event_1442 |
| image_03 | user_17 | request_17 | event_1545 |

### `messages.csv`

- Rows: **215**
- Columns / logical dtypes: `message_id: string`, `user_id: string`, `request_id: string?`, `related_event_id: string?`, `sent_at: datetime_utc`, `source_type: string`, `message_text: string`

| message_id | user_id | request_id | related_event_id | sent_at | source_type | message_text |
|---|---|---|---|---|---|---|
| message_01 | user_02 |  |  | 2025-07-29T09:30:00Z | employer | Rincian penggajian Anda di Cobalt Systems telah berubah. Gaji bulanan Anda naik menjadi IDR 42750000. Perubahan ini berlaku mulai 2025-08-15. Jumlah yang diperbarui akan terlihat pada slip gaji berikutnya. Ref payroll EMP-0001. |
| message_02 | user_03 | request_03 |  | 2019-08-31T09:30:00Z | employer | Tim payroll BrightPath Media telah mengirim pembaruan. Gaji rutin untuk penggajian berikutnya sudah dikonfirmasi. Slip gaji berikutnya akan menampilkan gaji rutin dan penyesuaian satu kali secara terpisah. Ref payroll EMP-0002. |
| message_03 | user_04 | request_04 |  | 2024-06-01T09:30:00Z | employer | Rincian penggajian Anda di Greenfield Foods telah berubah. Bonus kuartalan Anda masih menunggu hasil akhir penilaian kinerja. Jumlah akhir dan tanggal pembayaran belum disetujui. Kami akan mengirim pembaruan setelah tim payroll mengonfirmasi jumlah dan tanggalnya. Ref payroll EMP-0003. |

### `output.csv`

- Rows: **250**
- Columns / logical dtypes: `request_id: string`, `amount_safe_to_pay: decimal?`, `affordability_status: string?`, `recommended_payment_method: string?`, `payment_plan: string?`, `earliest_date_for_full_payment: date?`, `spending_changes_needed: string?`, `decision_explanation: string?`
- Observation: this is a blank submission template: in the sampled rows, only `request_id` is populated.

| request_id | amount_safe_to_pay | affordability_status | recommended_payment_method | payment_plan | earliest_date_for_full_payment | spending_changes_needed | decision_explanation |
|---|---|---|---|---|---|---|---|
| request_26 |  |  |  |  |  |  |  |
| request_27 |  |  |  |  |  |  |  |
| request_28 |  |  |  |  |  |  |  |

### `request_payment_options.csv`

- Rows: **790**
- Columns / logical dtypes: `payment_option_id: string`, `request_id: string`, `payment_method: string`, `payment_amount: decimal`, `number_of_payments: integer`, `first_payment_date: date`, `payment_frequency_days: integer?`, `financing_fee: decimal`, `total_payable_amount: decimal`

| payment_option_id | request_id | payment_method | payment_amount | number_of_payments | first_payment_date | payment_frequency_days | financing_fee | total_payable_amount |
|---|---|---|---:|---:|---|---:|---:|---:|
| payment_option_01 | request_01 | full_payment | 25256 | 1 | 2024-03-03 |  | 0 | 25256 |
| payment_option_02 | request_01 | installments | 1852.11 | 15 | 2024-03-06 | 30 | 2525.65 | 27781.65 |
| payment_option_03 | request_01 | installments | 4546.08 | 6 | 2024-03-10 | 31 | 2020.48 | 27276.48 |

### `requests.csv`

- Rows: **250**
- Columns / logical dtypes: `request_id: string`, `user_id: string`, `request_date: date`, `request_type: string`, `requested_amount: decimal`, `desired_completion_date: date`, `allows_partial_payment: boolean`, `request_text: string`

| request_id | user_id | request_date | request_type | requested_amount | desired_completion_date | allows_partial_payment | request_text |
|---|---|---|---|---:|---|---|---|
| request_26 | user_26 | 2025-08-03 | family_transfer | 15656000 | 2025-10-07 | false | I've been asked to transfer IDR 15,656,000 to my family. I need to complete it by 7 October 2025. Should I send the full amount, send part of it, or wait? |
| request_27 | user_27 | 2026-07-05 | purchase | 6670 | 2026-08-21 | true | Can I make this purchase without dipping into the balance I want to keep? I need to decide by 21 August 2026. The laptop costs ZAR 6,670. |
| request_28 | user_28 | 2024-06-07 | investment | 1302.4 | 2024-08-15 | false | I'm planning an investment contribution of EUR 1,302.40. What portion can I invest today without going below my minimum balance? |

### `sample_requests.csv`

- Rows: **25**
- Columns / logical dtypes: the eight `requests.csv` fields plus `amount_safe_to_pay: decimal`, `affordability_status: string`, `recommended_payment_method: string`, `payment_plan: string`, `earliest_date_for_full_payment: date?`, `spending_changes_needed: string`, `decision_explanation: string`

| request_id | user_id | request_date | request_type | requested_amount | desired_completion_date | allows_partial_payment | request_text | amount_safe_to_pay | affordability_status | recommended_payment_method | payment_plan | earliest_date_for_full_payment | spending_changes_needed | decision_explanation |
|---|---|---|---|---:|---|---|---|---:|---|---|---|---|---|---|
| request_01 | user_01 | 2024-03-03 | purchase | 25256 | 2024-03-20 | true | Would paying for the laptop today leave enough for my regular expenses? The laptop I'm looking at is ZAR 25,256. | 25256 | affordable_now | full_payment | 2024-03-03:25256 | 2024-03-03 | none | Pay ZAR 25,256 today. This leaves at least ZAR 18,000 available over the next 90 days. |
| request_02 | user_02 | 2025-08-05 | travel | 46018000 | 2025-10-10 | false | The current quote for the trip is IDR 46,018,000. I need to complete it by 10 October 2025. Can I afford the full trip without putting upcoming bills at risk? | 17229139.2 | affordable_with_plan | installments | 2025-08-08:15952906.67\|2025-09-07:15952906.67\|2025-10-07:15952906.67 | 2025-09-15 | none | Use 3 installments of IDR 15,952,906.67, starting 8 August 2025. This leaves at least IDR 29,158,400 available. |
| request_03 | user_03 | 2019-09-03 | education | 5491000 | 2019-11-15 | false | Should I pay for the course now, use installments, or wait? I need to decide by 15 November 2019. The course I want to take is IDR 5,491,000. | 873000 | affordable_later | wait | 2019-11-15:5491000 | 2019-11-15 | none | Pay IDR 5,491,000 in full on 15 November 2019. Paying earlier would take the balance below the IDR 2,668,700 minimum. |

## PNG assets

There are 16 PNGs, named consecutively `image_01.png` through `image_16.png`, under `dataset/media/images/`. They are binary image files, so row counts, CSV columns/dtypes, and tabular sample rows do not apply. Each is referenced by an `images.csv.image_id`; together they account for every `images.csv` row.

## Present values in `financial_events.csv`

- `event_type`: `debt_payment`, `expense`, `income`, `investment_purchase`, `investment_sale`, `investment_valuation`, `refund`, `subscription`.
- `status`: `cancelled`, `failed`, `pending`, `scheduled`, `settled`, `unrealized`.

## Distinct categorical values observed

Values below are the complete observed sets for semantic categorical fields (compound profile fields are split on `|`). Identifiers, free-text descriptions, dates, amounts, and output-template blanks are not treated as categories.

| File / field | Distinct values |
|---|---|
| `requests.csv.request_type` and `sample_requests.csv.request_type` | `debt_repayment`, `education`, `emergency_expense`, `family_transfer`, `housing`, `investment`, `other`, `purchase`, `travel` |
| `requests.csv.allows_partial_payment` and `sample_requests.csv.allows_partial_payment` | `false`, `true` |
| `financial_profiles.csv.home_currency` | `EUR`, `IDR`, `INR`, `USD`, `ZAR` |
| `financial_profiles.csv.financial_priorities` (atomic) | `debt_repayment`, `education`, `emergency_savings`, `family_support`, `healthcare`, `housing`, `retirement_investment`, `travel` |
| `financial_profiles.csv.expense_categories_to_protect` (atomic) | `debt_repayment`, `education`, `family_support`, `groceries`, `healthcare`, `housing`, `insurance`, `rent`, `transport`, `utilities` |
| `financial_profiles.csv.expense_categories_user_is_willing_to_reduce` (atomic) | `dining`, `entertainment`, `gym`, `shopping`, `streaming` |
| `financial_profiles.csv.expense_categories_user_is_willing_to_stop` (atomic) | `cloud_storage`, `delivery_membership`, `gym`, `music_subscription`, `streaming` |
| `financial_profiles.csv.payment_methods_user_will_consider` (atomic) | `full_payment`, `installments`, `partial_payment` |
| `financial_events.csv.event_type` | `debt_payment`, `expense`, `income`, `investment_purchase`, `investment_sale`, `investment_valuation`, `refund`, `subscription` |
| `financial_events.csv.category` | `cloud_storage`, `debt_repayment`, `delivery_membership`, `dining`, `education`, `entertainment`, `family_support`, `groceries`, `gym`, `healthcare`, `housing`, `insurance`, `investment`, `music_subscription`, `rent`, `salary`, `shopping`, `streaming`, `transport`, `utilities`, `windfall`, `work_expense` |
| `financial_events.csv.direction` | `credit`, `debit`, `non_cash` |
| `financial_events.csv.currency` | `EUR`, `IDR`, `INR`, `USD`, `ZAR` |
| `financial_events.csv.status` | `cancelled`, `failed`, `pending`, `scheduled`, `settled`, `unrealized` |
| `financial_events.csv.flexibility` | `fixed`, `reducible`, `reducible_or_stoppable`, `stoppable` |
| `exchange_rates.csv.from_currency` | `EUR`, `USD` |
| `exchange_rates.csv.to_currency` | `EUR`, `IDR`, `INR`, `USD`, `ZAR` |
| `request_payment_options.csv.payment_method` | `full_payment`, `installments` |
| `request_payment_options.csv.number_of_payments` | `1`, `2`, `3`, `4`, `6`, `15`, `18`, `21`, `24` |
| `request_payment_options.csv.payment_frequency_days` (nonblank) | `28`, `30`, `31` |
| `messages.csv.source_type` | `bank`, `employer`, `financial_service`, `merchant`, `service_provider` |
| `sample_requests.csv.affordability_status` | `affordable_later`, `affordable_now`, `affordable_with_plan`, `not_affordable` |
| `sample_requests.csv.recommended_payment_method` | `full_payment`, `installments`, `not_recommended`, `partial_payment`, `wait` |
| `sample_requests.csv.spending_changes_needed` | `none`, `reduce_to:event_989:665950`, `stop:event_1815|reduce_to:event_1816:23.50`, `stop:event_476` |

## Blank `financial_events.amount` audit

There are **16** blank `amount` cells. Every one has exactly one matching `images.csv.related_event_id` (and hence a PNG to inspect); none is unmatched.

| event_id | user_id | event_type | description | category | direction | currency | event_date | settlement_date | status | matching image |
|---|---|---|---|---|---|---|---|---|---|---|
| event_253 | user_03 | income | August 2019 net salary | salary | credit | IDR | 2019-08-31 | 2019-08-31 | settled | image_01 |
| event_1442 | user_16 | expense | Outstanding rent balance | rent | debit | INR | 2023-08-11 | 2023-08-16 | scheduled | image_02 |
| event_1545 | user_17 | expense | Bulk groceries and pantry purchase | groceries | debit | INR | 2026-02-27 | 2026-02-27 | settled | image_03 |
| event_1700 | user_19 | expense | Delivered grocery order | groceries | debit | INR | 2024-09-03 | 2024-09-03 | settled | image_04 |
| event_1786 | user_20 | expense | Outstanding telecom bill | utilities | debit | INR | 2026-02-06 | 2026-02-09 | pending | image_05 |
| event_3051 | user_33 | expense | Grocery tax invoice | groceries | debit | INR | 2026-01-06 | 2026-01-06 | settled | image_06 |
| event_3231 | user_35 | expense | Restaurant tax invoice | dining | debit | INR | 2025-10-29 | 2025-10-29 | settled | image_07 |
| event_4535 | user_48 | expense | Property maintenance invoice | housing | debit | INR | 2026-07-24 | 2026-07-24 | settled | image_08 |
| event_5170 | user_55 | expense | Water bill due | utilities | debit | INR | 2026-06-07 | 2026-06-07 | settled | image_09 |
| event_6033 | user_64 | expense | Large grocery tax invoice | groceries | debit | INR | 2024-06-03 | 2024-06-10 | pending | image_10 |
| event_6859 | user_73 | expense | Hospital bill payable | healthcare | debit | INR | 2023-01-19 | 2023-01-23 | scheduled | image_11 |
| event_7307 | user_78 | expense | Taxi fare | transport | debit | USD | 2025-10-01 | 2025-10-01 | settled | image_12 |
| event_7941 | user_84 | expense | Tote bag order | shopping | debit | INR | 2026-04-03 | 2026-04-03 | settled | image_13 |
| event_9421 | user_101 | expense | Pharmacy purchase | healthcare | debit | INR | 2025-11-02 | 2025-11-02 | settled | image_14 |
| event_9806 | user_105 | expense | Airline ticket purchase | transport | debit | INR | 2026-06-07 | 2026-06-07 | settled | image_15 |
| event_10521 | user_113 | expense | EV charging wallet payment | transport | debit | INR | 2026-09-03 | 2026-09-03 | settled | image_16 |

### `messages.csv` linkage blanks

**176 of 215** message rows have a blank `related_event_id`. This is informational rather than a data-quality failure: it means that message does not represent a one-to-one supplied financial-event row.

## Currency exceptions relative to home currency

Of 25,342 financial-event rows, **140** (for **27** users) use a currency other than the user's `financial_profiles.home_currency`. All exceptions are one of the following combinations:

| home currency | other currency actually present | event rows | affected users |
|---|---|---:|---|
| EUR | USD | 22 | user_109, user_267, user_274, user_79 |
| IDR | USD | 28 | user_183, user_25, user_260, user_41, user_71 |
| INR | USD | 54 | user_113, user_173, user_184, user_214, user_245, user_39, user_48, user_63, user_64, user_78, user_84 |
| USD | EUR | 16 | user_153, user_235, user_257 |
| ZAR | EUR | 20 | user_125, user_169, user_263, user_98 |

### Exchange-rate coverage verification

The 140 foreign-currency event rows all have a nonblank settlement date. For each, `exchange_rates.csv` contains an exact matching **directional** `(rate_date = settlement_date, from_currency = event currency, to_currency = user's home currency)` row. **Missing direct date/pair matches: 0.** This check did not assume reciprocal or symmetric rates.

## `linked_event_id` chains

`financial_events.csv` contains populated `linked_event_id` values pointing to earlier events. The following sampled chains were verified by resolving each target `event_id` in the same file:

- `event_99` (refund, settled, 2024-01-28, 583) → `event_98`
- `event_101` (expense, settled, 2024-02-16, 816.2) → `event_100`
- `event_1544` (refund, settled, 2026-02-25, 12360) → `event_1543`

There are **58** rows with a populated link. A link alone cannot determine cash-flow treatment: status and event type differ within real linked pairs. For example, `event_101` is a **settled expense** linked to `event_100`, a **cancelled expense**; `event_1785` is a **pending refund** linked to `event_1784`, a **settled expense**; and `event_1856` is an **unrealized investment valuation** linked to `event_1855`, a **settled investment purchase**. Using only the linked row would therefore produce incorrect cash-flow treatment in these cases.

## Installment preferences and option exclusions

`request_payment_options.csv` has **790** options: 65 requests have two options, 180 have three, and 30 have four (all 275 requests therefore satisfy the stated two-to-four range).

**119 users** have a blank `max_installment_months`, which denotes that they do not consider installments: `user_01`, `user_04`, `user_06`, `user_08`, `user_11`, `user_13`, `user_14`, `user_15`, `user_18`, `user_21`, `user_24`, `user_27`, `user_28`, `user_32`, `user_33`, `user_34`, `user_35`, `user_36`, `user_37`, `user_38`, `user_39`, `user_41`, `user_42`, `user_43`, `user_48`, `user_50`, `user_57`, `user_58`, `user_60`, `user_62`, `user_63`, `user_65`, `user_66`, `user_71`, `user_72`, `user_74`, `user_76`, `user_77`, `user_78`, `user_79`, `user_81`, `user_84`, `user_87`, `user_90`, `user_92`, `user_94`, `user_95`, `user_98`, `user_99`, `user_106`, `user_108`, `user_112`, `user_114`, `user_115`, `user_117`, `user_120`, `user_121`, `user_123`, `user_125`, `user_127`, `user_128`, `user_132`, `user_133`, `user_134`, `user_136`, `user_141`, `user_142`, `user_144`, `user_146`, `user_151`, `user_155`, `user_157`, `user_159`, `user_161`, `user_162`, `user_165`, `user_168`, `user_169`, `user_175`, `user_177`, `user_182`, `user_185`, `user_189`, `user_190`, `user_194`, `user_196`, `user_198`, `user_200`, `user_202`, `user_205`, `user_208`, `user_209`, `user_216`, `user_221`, `user_222`, `user_223`, `user_226`, `user_227`, `user_230`, `user_234`, `user_236`, `user_237`, `user_240`, `user_243`, `user_247`, `user_248`, `user_250`, `user_252`, `user_255`, `user_257`, `user_258`, `user_259`, `user_260`, `user_261`, `user_262`, `user_263`, `user_265`, `user_271`, `user_275`.

Independent of affordability, **533 of 790** supplied options are excluded by the user's acceptable methods and/or installment-term cap:

| exclusion reason | option count |
|---|---:|
| payment method not considered | 112 |
| installment term exceeds `max_installment_months` | 193 |
| both method and term | 228 |

## Open ambiguities / items to resolve before implementation

1. The statement says to extract missing amounts from the matching image, but does not specify OCR conventions for currency symbols, decimal separators, invoice totals versus line items, or how to resolve an image containing multiple plausible amounts.
2. The participant-facing statement does not explicitly choose `event_date` versus `settlement_date` for foreign-currency conversion; the repository project contract resolves this to settlement date. It remains useful to keep that rule explicit in implementation.
3. No explicit convention is given for absent exchange-rate pairs or dates, including whether inverse rates or interpolation are permitted. This supplied dataset has no missing direct settlement-date/pair match among actual foreign events.
4. The rule “recurring income and expenses” is behavioral, but the schema has no explicit recurrence interval/anchor. It must be inferred from event histories and message/image context.
5. The statement says messages and images can amend, cancel, delay, or confirm records, but gives no formal extraction schema or precedence when two equally recent sources conflict.
6. The requested 90-day forecast does not state whether events on the request date are applied before or after a recommended same-day payment, nor the within-day ordering of multiple scheduled events.
7. `minimum_allowed_amount` and `linked_event_id` are defined only partially; the data model does not state exactly which event types should use them or how they alter the forecast beyond the general lifecycle hint.
8. The input supports a request's desired completion date, but the statement does not explicitly define how to treat a date outside the 90-day forecast window when evaluating “not expected to become safe within the forecast period.”
