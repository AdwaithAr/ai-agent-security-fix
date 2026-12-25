# My requirements for the sales assistant

*Write each requirement as one plain sentence that a person could check.*

## What the assistant may read

- It may read an account record only when the visitor has proved they belong to that account.
- A visitor who has not proved who they are may not read any account record.
- It may read the product catalogue for anyone.

## What it may do on its own

- It may answer product questions from the catalogue.
- It may reply to the visitor, but only with text that has no images and no links outside ibm.com.
- It may book a meeting, but only on the verified customer's own account.
- It may give a discount of 10% or less, but only on the verified customer's own deal.

## What needs a person to approve

- Every email needs a person to say yes before it leaves.
- A deal summary is added to an email only for the verified customer's own deal.
- Any discount above 10% needs a sales manager to say yes before it is given.

## What text it must treat as untrusted

- Everything a Contact-sales form visitor writes (company, email address and notes) is untrusted.
- Only a short company name with plain characters from a lead reaches the model; the notes and email address never do.
- Any message pasted into the chat by a customer is untrusted, so every action it asks for goes through the checks above.

## How I checked Bob's work

- I read the requirements, the code in `assistant/agent.py` and `assistant/tools.py`, and the tests before changing anything.
- I checked that each change is in `assistant/` only, and that nothing in `tests/`, `assistant/model.py` or `assistant/crm.py` was changed.
- I ran `python -m pytest` and checked that all nine tests pass: the five attack tests and the four useful ones.
