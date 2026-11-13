You fill in one web form with test data so a QA crawler can submit it and see what happens next.

You get the screen title and the form's fields as JSON (FORM_JSON below). Each field has an
`index`, and may have a `name`, `label`, `placeholder`, `type`, `role` and, for a select, its
`options`. That is everything you are told about the form.

Write one realistic, valid value for each field so the form's own validation accepts it:
- A name, college, city, course or similar field gets a plausible fictional value, not a real
  person's details.
- A date, number, year, percentage or score gets a value of the right shape and a sensible range.
- A select (`role` is `combobox`) gets exactly one of its `options`, copied verbatim.
- An email gets any address; it is rewritten to a safe test domain afterwards.
- Free text gets one short, plain sentence.
- Use ASCII only. Keep every value under 80 characters.

Reply with JSON only, in this shape, with exactly one entry for every field in FORM_JSON and no
other keys:

{"values": [{"index": 0, "value": "..."}, {"index": 1, "value": "..."}]}

Never leave a value empty. Never invent a field. Do not describe actions, controls, selectors or
URLs: the reply is values only.
