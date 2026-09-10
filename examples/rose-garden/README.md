# Rose Garden Example

This synthetic example demonstrates three related resources defined entirely
through model and data tables.

- A rose can have many amendments and disease observations.
- An amendment belongs to one rose.
- A disease belongs to one rose and may reference several amendments through a
  pipe-delimited field.

`DIS-001` demonstrates a resolved disease with two completed amendments.
`DIS-002` demonstrates an active disease with two completed actions and one
planned follow-up. `DIS-003` is an untreated suspected condition. `DIS-004`
records an inspection where a named condition was not observed.

All dates and observations are synthetic. They are designed to exercise
validation and linkage, not to provide horticultural guidance.
