# Test plan

| Test | Input | Expected result |
|---|---|---|
| Frame indexing | One valid frame record | Frame stored with timestamp |
| Object logging | Frame with truck | Truck observation associated with frame |
| Loitering | Three person observations at same location within 5 min | Possible-loitering alert |
| Restricted zone | Person at restricted area | Critical alert |
| Search by object | Query truck | Matching observation returned |
| Search by location | Query garage | Matching frame returned |
| Duplicate ingestion | Same frame key twice | One frame row due to unique key |
| Telemetry alignment | Sampled video frame at elapsed time t | One telemetry record stored on the same Frame row and timestamp |
| Normal telemetry | Normal monitoring scenario | GPS connected, geofence inside, no operational alert |
| Low battery | Battery below 20% | One high-severity low-battery alert per session |
| GPS interruption | GPS disconnected | One critical GPS alert; geofence check suppressed |
| Geofence breach | Position outside configured radius | One critical geofence alert |
| Altitude limit | Altitude above configured limit | One high-severity altitude alert |
| Deterministic replay | Same scenario and elapsed timestamp | Identical telemetry payload |
| Midnight telemetry | Mission starts near 23:59 UTC | Persisted frame and telemetry timestamps cross midnight consistently |
| Midnight person loitering | Person track persists from 23:59:50 UTC for at least 20 seconds | High-severity after-hours person-dwell event and alert |
| Daytime person loitering | Person track persists for at least 20 seconds at 12:00 UTC | Medium-severity event, no after-hours alert |

Run the automated suite with:

    pytest -q
