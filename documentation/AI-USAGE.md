# Sources and AI assistance

Lucas Liu, COSC 329 Learning Analytics

## Project material

This project builds on an earlier Bayesian Study Planner release. The report uses results from simulated inputs. [Test record](TESTING.md)

The topic states, preparation gap table, probability endpoints, interpolation rules, utility weights, action lengths and scheduling hours are design assumptions. No external student dataset was used.

## Software and protocol references

- [pgmpy](https://pgmpy.org/) supplies the discrete Bayesian network, conditional probability tables and belief propagation implementation.
- [Radicale version 3 documentation](https://radicale.org/v3.html) describes the local calendar service.
- [RFC 4791, Calendaring Extensions to WebDAV](https://datatracker.ietf.org/doc/html/rfc4791) describes CalDAV collection and event operations.
- [icalendar](https://icalendar.readthedocs.io/) handles the event data exchanged with the calendar service.

The direct package versions are in [requirements.txt](../requirements.txt).

## AI disclosure

**Bayesian model.** I designed the Bayesian network in [model/bayesian.py](../model/bayesian.py) and selected the conditional probability table (CPT) values by hand, without AI assistance. Codex later refactored the Python implementation while preserving the network structure and probability values.

**Backend.** OpenAI ChatGPT generated the code in the [backend folder](../backend/) including [server.py](../backend/server.py) and [calendar_api.py](../backend/calendar_api.py). This code hosts the web application, connects the model to the interface and communicates with the local calendar through CalDAV to read and save events.

**Testing.** I designed the test cases and set the pass criteria. ChatGPT with Codex implemented the tests from my specifications and saved the results as CSV files. [Test code](../tests/) · [Recorded results](../tests/evidence/)

**Documentation.** I wrote most of the model guide. ChatGPT helped organize and format it and document the calendar integration. Codex helped edit the final project documentation. [Model guide](MODEL.md)

ChatGPT assisted with the interface and demonstration cases.

ChatGPT with Codex also helped with Docker setup, file organization, import and link updates, and automated build checks.
