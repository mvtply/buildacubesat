**Flight Software Meeting Notes 2026-03-15**

**Attendees:**
Brett Muir
Nate Gay

Main focus was on improving the software collaboration process for the Build a Cubesat (BaC) project. Noting current lack of clearly defined goals/processes.

Nate showed me some of the tools/processes they use for handling collaborative development on their PROVES project. I shared some of the approaches that CalgaryToSpace used during FrontierSAT developments. What worked well, what didn't.

**The key action items identified in the meeting are:**
1. Formalizing the onboarding process.
2. Creating system diagrams (using Mermaid).
3. Figuring out if there are development boards that could be used for local testing.
4. Developing a ticketing/status system (like a Kanban board, possibly on Codeberg).

1. This one seems important to establish because it seems like lots of people want to help but don't know how or don't have permissions.

At Calgary to space we have google slide onboarding decks for each subteam. When a new member joins they are sent a link to the deck which provides a high level intro and a quick start guide for how to start contributing. They usually also include a few basic questions and instructions to email a certain person to prove they actually read the slides. The software team also has instructions on how to get added to the GitHub.

2. As I haven't been following the BaC software closely I just ran through the codebase quick and found it a bit hard to orient myself. I'm a visual person and I didn't see any diagrams. Thought that might help improve clarity.

3. We used manufacturer stm32 dev boards for software team members to test their code on initially before the OBC.

4. This would help with knowing who's working on what.