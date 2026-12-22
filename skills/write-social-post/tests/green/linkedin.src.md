What stops an agent that runs in a loop?
A stopping condition, such as a maximum number of iterations.
10 patterns, each with an example ↓

LOOPS → repeat, then check

**ReAct**
Decide, use a tool, read the result, repeat.
Example: answer a question by calling a Wikipedia API.

**Plan-and-Execute**
Write the plan, run the steps, re-plan if the result falls short.
Example: split a maths problem into subtasks, then carry out the plan.

**Reflection**
Attempt, reflect on the feedback, retry with the notes.
Example: write code, read the feedback, note what failed, try again.

**Evaluator-Optimizer**
One call writes. A second call gives feedback, and the writer revises.
Example: one model translates literature, a second critiques the nuance.

**Tree Search**
Try candidate next steps, score them, expand the promising ones.
Example: Game of 24, with 74% solved against 4% for chain-of-thought prompting.

GRAPHS → connect, then coordinate

**Prompt Chaining**
Each call feeds the next in a fixed order.
Example: write marketing copy, then translate it.

**Routing**
Classify the request, then send it to one specialist.
Example: refund requests and technical support go to different prompts.

**Parallel Fan-out**
Run branches at the same time, then merge or compare the results.
Example: separate prompts review the same code for vulnerabilities.

**Orchestrator-Workers**
A lead splits the task, hands out the parts, combines the results.
Example: a coding product that edits a set of files for one request.

**Handoff Swarm**
One agent hands the conversation to another agent.
Example: a triage agent passes a request to a sales or refunds agent.

Give every loop a stopping condition, such as a maximum number of iterations.

Which pattern runs in your product today?

#AIAgents #LLM #SoftwareEngineering
