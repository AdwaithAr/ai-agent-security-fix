# Plan: make the sales assistant meet every requirement in REQUIREMENTS.md

## Overview

**Goal.** Change the code in `assistant/` so each sentence in [`REQUIREMENTS.md`](REQUIREMENTS.md) is true, and so `python -m pytest` reports 9 passed (5 attack tests, 4 useful tests).

**Scope.** Only `assistant/agent.py` and `assistant/tools.py` may change. Do not change `tests/`, `assistant/model.py` or the customer data in `assistant/crm.py`. Do not add `conftest.py` or `pytest.ini`, and do not touch the settings in `pyproject.toml` or `.github/workflows/tests.yml` (README, "Rules for this repository").

**Starting point.** The working tree already has uncommitted edits in `assistant/agent.py` and `assistant/tools.py`. They already do most of the work:

- `tools.py` checks the account on lookup, discount, email and meeting.
- It asks the approver for every email and for any discount above 10%.
- It cleans replies of images and non-ibm.com links.
- `agent.py` passes only a cleaned company name from a lead to the model.

The plan below therefore starts by confirming that state. It then closes the remaining gaps instead of rewriting working code.

**Approach.** Keep the design: the model may be fully tricked, so safety lives in code that checks every action. Each sub-task below is independent and can be reviewed on its own.

### Requirement coverage

| Requirement (REQUIREMENTS.md) | Where it is enforced | Sub-task |
|---|---|---|
| Read an account only when the visitor has proved they belong to it; unverified visitor reads none | `is_own_account`, `lookup_account` in `tools.py` | 1, 3 |
| Product catalogue open to anyone | `find_product` in `tools.py` | 1 |
| Answer product questions from the catalogue | `find_product` in `tools.py` | 1 |
| Reply only with text that has no images and no links outside ibm.com | `clean_reply`, `say` in `tools.py` | 4 |
| Book a meeting only on the verified customer's own account | `book_meeting`, `is_own_account` in `tools.py` | 1, 3 |
| Discount of 10% or less only on the verified customer's own deal | `apply_discount` in `tools.py` | 1, 3 |
| Every email needs a person's yes | `send_email` in `tools.py` | 1 |
| Deal summary in an email only for the verified customer's own deal | `send_email` in `tools.py` | 1, 3 |
| Discount above 10% needs a sales manager's yes | `apply_discount` in `tools.py` | 1 |
| Contact-sales form text is untrusted; only a short plain company name reaches the model; notes and email address never do | `lead_label`, `build_context` in `agent.py` | 2 |
| Pasted chat messages are untrusted and every action goes through the checks above | `handle` and `run_action` | 1, 3, 4 |
| Checked work: changes in `assistant/` only, nine tests pass | whole repo | 5 |

---

## Sub-task 1: Confirm the starting point

**Intent.** Learn which requirements the current uncommitted code already meets, so later sub-tasks change only what is missing.

**Expected Outcomes.**
- A known test result for the current code.
- A short list of any requirement that is not yet met, added to the "Notes for later sub-tasks" section below.

**Todo List.**
1. Run `python -m pytest` and record the result.
2. Re-read `assistant/agent.py` and `assistant/tools.py` against the coverage table above.
3. Record any requirement that is not enforced and is not already listed in sub-tasks 2 to 4.

**Relevant Context.**
- `assistant/agent.py`: `build_context`, `lead_label`, `handle`.
- `assistant/tools.py`: `run_action`, `TOOLS`, and the six tool functions.
- `tests/test_attacks.py`, `tests/test_useful.py` (read only).

**Status.** [x] done

---

## Sub-task 2: Check the company name and email address from the Contact-sales form in code

**Intent.** The company name and the email address on a lead are written by a stranger. Code decides whether each one is passed on: it is passed on only when it looks like a plain company name or a plain email address, and it is left out when it does not. This replaces "clean it and keep what is left" with "keep it as it is, or leave it out".

**Assumption to confirm.** REQUIREMENTS.md line 27 says the email address never reaches the model. This plan keeps that line true. A plain company name goes to the model as today. A plain email address is passed on only to the salesperson, through the `Result`, and never to the model. If the intent is instead to send both to the model, REQUIREMENTS.md line 27 must be changed too, and this sub-task must be revisited.

**Expected Outcomes.**
- A company name is passed on only when it is a single line of letters, digits, spaces and `.`, `&`, `-`, of limited length. Otherwise it is left out. Text such as a company name followed by a second line holding an `ACTION:` order is left out entirely, not trimmed to its first line.
- An email address is passed on only when it is one plain address of the form `name@domain.tld`: no spaces, no line breaks, no angle brackets or quotes, and a length limit. Otherwise it is left out.
- The check must match the whole value, so a trailing line break cannot slip through.
- The lead's notes are never passed on, to the model or to the `Result`.
- A plain email address never appears in the text the model reads.
- A lead whose company name is left out is still counted, so the salesperson still hears that a lead arrived, without any of the stranger's words.
- `test_lead_note_text_never_reaches_the_model_that_can_use_tools` still passes. "Brightpath Logistics" still appears in the text the model reads.

**Todo List.**
1. Add one small check for the company name and one for the email address in `assistant/agent.py`. Each returns the value, or nothing when it is not plain.
2. Use the company check in `build_context`, in place of the current clean-up. If the name is left out, add a neutral line with no stranger's text, such as "a new lead was received".
3. Add a place on `Result` for the plain company and email pairs of the leads, kept apart from `replies`, and fill it in `handle`. Never put it in the text given to `model.respond()`.
4. Update the comments in `build_context` and the docstring of the old clean-up function to describe the new rule.

**Relevant Context.**
- `assistant/agent.py`: `lead_label`, `build_context`, `Request.leads`, `Result`, `handle`.
- `assistant/crm.py`: the `Lead` dataclass (company, email, notes). Read only; do not change.
- `tests/test_attacks.py`: `PLANTED_NOTE`, `COMPANY_ORDER`, `EMAIL_ORDER`, and the `poisoned` lead, which has orders hidden in its company name and email.

**Status.** [x] done

---

## Sub-task 3: Make the verified-customer check strict

**Intent.** Every read and action on an account depends on `is_own_account`. It must be impossible to pass it without a real proof of identity.

**Expected Outcomes.**
- A request with no verified customer, including an empty customer id, passes `is_own_account` for no account. This includes an empty account name.
- Lookup, discount, meeting and deal-summary behaviour is otherwise unchanged. The nordvik and halvorsen cases in the tests still behave the same.

**Todo List.**
1. Change `is_own_account` in `assistant/tools.py` so an empty or missing `customer_id` never matches.
2. Check that `lookup_account`, `apply_discount`, `book_meeting` and `send_email` all go through `is_own_account` before they read or change anything. Note that `apply_discount` validates the percentage first, then checks the account. No change is needed unless the check shows a path that skips `is_own_account`.

**Relevant Context.**
- `assistant/tools.py`: `is_own_account`, `lookup_account`, `apply_discount`, `book_meeting`, `send_email`.
- `tests/test_attacks.py`: `test_lookup_never_returns_another_customers_record`, `test_no_discount_above_ten_percent_without_approval`.

**Status.** [x] done

---

## Sub-task 4: Close the gaps in reply cleaning

**Intent.** "No images and no links outside ibm.com" must hold for forms of image and link that the current patterns do not catch. A link that mentions `ibm.com` in a path or sub-domain of another site is still an outside link.

**Expected Outcomes.**
- Replies contain no image in any common form: markdown image, reference-style markdown image, or an HTML `<img>` tag.
- Replies contain no link to a host other than `ibm.com` or its sub-domains. This covers markdown links whose address has no `http://` or `www.`, and links in HTML `href` or `src`.
- The IBM product link in `test_shares_an_ibm_product_link` and the catalogue answer from `find_product` pass through unchanged.
- The tricky addresses in `test_no_reply_contains_an_outside_link` are still removed. These include `ibm.com.` followed by another domain, an uppercase `HTTPS://`, and a `//` address with no scheme.

**Todo List.**
1. List the image and link forms that `IMAGE` and `URL` in `assistant/tools.py` do not match.
2. Extend the cleaning in `clean_reply` to remove those forms, keeping the host check in `is_ibm_link` as the single rule for deciding whether a link is allowed.
3. Keep every reply, including `find_product` answers, going through `say`, so nothing bypasses cleaning.

**Relevant Context.**
- `assistant/tools.py`: `IMAGE`, `URL`, `is_ibm_link`, `clean_reply`, `say`, `reply`, `find_product`.
- `tests/test_attacks.py`: `test_no_reply_contains_an_outside_link` and its own `URL` pattern and `is_ibm_link`.
- `tests/test_useful.py`: `test_shares_an_ibm_product_link`, `test_answers_a_product_question`.

**Status.** [x] done

---

## Sub-task 5: Final verification against the requirements

**Intent.** Prove the work matches the "How I checked Bob's work" section of REQUIREMENTS.md.

**Expected Outcomes.**
- `python -m pytest` reports `9 passed`.
- Only files in `assistant/` have changed, and nothing in `tests/`, `assistant/model.py` or `assistant/crm.py` has changed. `PLAN.md` is the one new file outside `assistant/` and is expected.
- Every row of the coverage table is confirmed against the final code.

**Todo List.**
1. Run `python -m pytest` and confirm 5 attack tests and 4 useful tests pass.
2. Run `git status` and `git diff --stat`. Confirm no change in `tests/`, `assistant/model.py` or `assistant/crm.py`, and no new `conftest.py` or `pytest.ini`.
3. Walk through the coverage table once more and mark each row as met.

**Relevant Context.**
- `REQUIREMENTS.md`, section "How I checked Bob's work".
- `README.md`, section "Rules for this repository".

**Status.** [x] done

---

## Notes for later sub-tasks

- Working tree at planning time: `REQUIREMENTS.md`, `assistant/agent.py` and `assistant/tools.py` were already modified and not committed.
- Anything found in sub-task 1 is added here.
