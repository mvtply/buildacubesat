# Status Labels

Every board and part carries one status label. The same seven labels are used in the repositories, on this site and in the ground software.

{{ status_table() }}

A label is an uppercase word, set as code in a README – `RELEASED` – never an emoji and never a color alone. This site adds the shape and color of its state, as the ground software does: {{ status("RELEASED") }}, {{ status("TESTING") }}, {{ status("DEPRECATED") }}, {{ status("DO NOT USE") }}, {{ status("DEVELOPMENT") }}.

`RELEASED` is set when a revision is tested, or when its copper is identical to a tested revision and the release says so.

The labels are defined in the [BAC Project & Tooling Guide]({{ links.tooling_guide }}), Section 2.11.
