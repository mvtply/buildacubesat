# Flight Software Meeting Notes 2026-03-29

**Attendees:**
Manuel, Nate

**Observers:**
Human

## EPS update

Manuel shared that EPS sample boards with an STM32F405 and dual CAN should be ready to ship in April. Boards will go to Gui, Nate, and Codeflight so we can begin running code on actual hardware.

## Flight software roadmap

Nate and Manuel agreed that it would be useful to define an outline of the next steps and near-term goals for flight software development. They also agreed that project goals should be discussed as a group so we can align on where we want to go and how to get there. Clarity of goals and alignment is still lacking a bit, which ties into the next topic.

## Project Overview and onboarding documentation

Manuel is working on a high level project overview, that will be the basis for turning the docs repo into a MkDocs site. His idea is to have a general "Devloping with BAC" doc and the individual onboarding docs for software, hardware and structure. He will open an issue to discuss how we want to structure onboarding and project visibility so it is easier for contributors to understand:

* what is happening now
* what comes next
* where they can jump in and help

## Code reviews and testing

We agreed that code review is currently difficult because there are no automated tests yet. As Nate put it, it is possible to read what the code is supposed to do, but not to verify that it actually does it. Improving this is a near-term priority.

A major step here will be the Texas State University team setting up a self-hosted runner for automated testing and linting of the repo. Nate said this should be up and running within about a week.

## PR #14 / Fprime discussion

Nate and Manuel briefly touched on the recent discussion in PR #14 about Fprime on the STM32s. This had escaped Manuel's attention, and he will follow up by opening an issue so it can be discussed properly.

## Next actions

* EPS sample boards to be shipped in April
* Open an issue about onboarding and project structure / visibility
* Open an issue to follow up on the Fprime discussion
* Wait for the self-hosted runner for testing and linting to come online

## Next meeting

**Sunday March 15, 17:00 UTC**