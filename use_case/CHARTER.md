# Project charter

<!--
  Fill this in during TC1 Step 4, from your Getting to Concreteness form.
  Later weeks' notebooks read this file and stop if it is still the template.
  That is on purpose.
-->

**Department:** Payroll

**Working title:** Payroll Submission Automation

---

## The problem

**Who has it?** One real role, not a department.

Payroll Representatives

**What are they trying to do?**

Enter client payroll information into our internal payroll processing system.

**How do they handle it today?**

They manually review the handwritten, unstructured data and then hand-enter it into our system.

**What does that cost — time, money, risk, or relationships?**

This process takes significantly longer for payroll reps, costing them time toward higher value tasks and costing the company operational overhead.

**The problem in one sentence. No solution in it.**

A dramatic reduction in payroll processing time as a result of manual entry for unstructured, handwritten payroll data.

---

## Success

**What does the new world look like for that person?**

The payroll reps will act as humans in the loop, performing a review instead of the data entry.

**How would the firm measure it? Which numbers should move?**

There should be a decrease in the time it takes to process one payroll. Week 8 adds a measurable extraction-quality bar for the review step: on held-out synthetic pages the fine-tuned model reproduced 96% of fields and got 60% of rows fully correct, so reviewers still check every row. Time per payroll has not been measured.

---

## The first product

**Your solution in one sentence.**

A pipeline with a VLM backend that extracts handwritten data and structures it for automated entry into the payroll database.

**Input → Output.** Be specific enough that someone could build it wrong and you
would notice.

| | |
| --- | --- |
| **In** | Client payroll form containing the following handwritten information: Employee Last Name,Pay Rate(Optional),Reg Hours,OT Hours,Vacation Hours,Sick Hours,Holiday Hours,PTO Hours,Other Hours,Cash Tips Amount,Credit Tips Amount,Bonus Amount,Commission Amount,Other Amount,Department (optional),Deduction Code (Optional),Deduction Amount (Optional),Project (optional),Job (optional) |
| **Out** | A csv containing the following information: Employee Last Name,Pay Rate(Optional),Reg Hours,OT Hours,Vacation Hours,Sick Hours,Holiday Hours,PTO Hours,Other Hours,Cash Tips Amount,Credit Tips Amount,Bonus Amount,Commission Amount,Other Amount,Department (optional),Deduction Code (Optional),Deduction Amount (Optional),Project (optional),Job (optional)|

> **Note (Week 8):** the extraction contract that was actually evaluated has 21 fields per employee row, including employee number and first name (the identifiers used to match the employee at import), not only last name. See `use_case/evals/golden.jsonl` for the row shape.

---

## Decisions made later

<!--
  Amended as the cohort goes. Keep the reasoning, not just the choice — Week 5
  asks you to defend your architecture against the options you rejected, and
  Week 10's handoff doc is largely this section.
-->

| Week | Decision | Why, and what you rejected |
| --- | --- | --- |
| 3 | Retrieval approach | <!-- TC3 --> |
| 5 | Agent architecture | <!-- TC5 --> |
| 8 | Model | Fine-tuned local VLM (`Qwen3-VL-2B-Instruct`, rank-4 LoRA) for the extraction step, on rectified page images: 0.963 field accuracy vs 0.793 prompted-only on 26 held-out synthetic pages. Rejected: a 7B model prompted (slower, not better), unrectified inputs (about 0.36 lower), a base with an unclear licence. Not yet compared with a closed model. See `08_Fine_Tuning/challenge/SUBMISSION.md`. |
