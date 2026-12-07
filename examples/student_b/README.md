# Student B teaching assets

These assets accompany Ch05–08 and Ch28–30. All identities, accounts, documents and approvals are synthetic. Original fixtures and deterministic checks are distinct from the executed studies under `studies/`. The model studies use the official DeepSeek API with authorized credentials; no real payment, email, internal data or production action is involved.

Run `python examples/student_b/check_assets.py` from the repository root. It checks fixture counts and contracts, account ownership and approval binding, routing constraints, reasoning constraints, retry bounds and linked releases. It does not measure model quality, cost savings or attack resistance.

Chapter fixtures are generated from explicit small scenario families. Variation within a family is limited; do not describe them as an independently collected benchmark. See `studies/README.md` for the 300 executed API calls, 368 CPU simulation records, exact reproduction commands and limitations. The API study is a single frozen teaching run, not a held-out production benchmark.


## Worked examples and instructor material

The chapter source register is versioned at `manuscript_metadata/chapter_references.json`. Run `python scripts/audit_chapter_references.py` from the repository root to check the chapter citations and regenerate the local reference register and BibTeX file under `editorial/chapter_references/`. Generated editorial reports are not required to build the book.

Install `python -m pip install -r examples/student_b/requirements.txt` for the Draft 2020-12 schema validator. Run `python examples/student_b/ch06/semantic_validator.py` to compare a valid freeze candidate with a structurally valid wrong-account candidate. `ch06/review_branches_schema.json` matches the complete branch schema in the manuscript. Run `python -m pytest tests/test_student_b_final_examples.py` to check the schemas, frozen failure examples, routing cost ledger and arithmetic. The [instructor notes](instructor_notes.md) cover all 42 review questions and seven assignments.
