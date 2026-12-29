# Test plan

| Test | Input | Expected result |
|---|---|---|
| Frame indexing | One valid frame record | Frame stored with timestamp |
| Object logging | Frame with truck | Truck observation associated with frame |
| Loitering | Three person observations at same location within 5 min | Possible-loitering alert |
| Restricted zone | Person at `restricted area` | Critical alert |
| Search by object | Query `truck` | Matching observation returned |
| Search by location | Query `garage` | Matching frame returned |
| Duplicate ingestion | Same frame key twice | One frame row due to unique key |

Run `pytest -q`.
