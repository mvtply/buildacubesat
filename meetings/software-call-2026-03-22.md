# Flight Software Meeting Notes 2026-03-22

**Attendees:**
- Nate
- Manuel

## Context
We discussed how to organize development in a way that
* works across different time zones and experience levels
* things simple and pragmatic
* communicates the current development goals clearly 

### Proposed Workflow

**1. Codeberg Projects (Kanban-based coordination)**

* Use Codeberg’s Projects feature as the central task board
* Tickets (issues) are the core unit of work:
  * Contributors can open tickets for things they want to work on
  * Tickets should include a short description of the idea/task
  * Discussion can happen directly in the ticket or during the weekly call
* Core maintainers can also create tickets to guide direction and define priorities

**2. Development Flow**

* Contributors pick or create tickets
* Work progresses independently and asynchronously
* Pull requests (PRs) are submitted when ready
* PRs are reviewed and discussed:

  * On Codeberg (async)
  * In the weekly call (sync), if needed

**3. Weekly Discord Call**

* Regular sync point for:

  * Open questions
  * Design discussions
  * PR reviews (where useful)

### Repository Structure
* We discussed whether to create a separate repository for experimentation
* Decision for now:
    * Keep everything in a single repo to avoid fragmentation
* If experimentation starts to create noise or confusion:
    * Revisit and potentially split into a dedicated experimental repo

### Overall Approach

* Keep things lightweight and accessible
* Prefer simple tooling over complex processes
* Lower the barrier for new contributors while still allowing structured progress

### Next Steps

* **Nate**:

  * Set up the initial project structure on Codeberg (Projects / boards)

* **Manuel**:

  * Create an onboarding document (Google Slides) to make it easier for new contributors to get started quickly (maybe based on the one used at Calgary to Space Brett mentioned)
  * Relatedly: Have a first pass at the system diagram