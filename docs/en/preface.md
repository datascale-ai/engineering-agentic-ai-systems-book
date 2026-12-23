# Preface

A user closes a conversation after an assistant reports that a request has been submitted. The service desk has no record of it. The transcript may contain a plausible explanation, a correctly formed tool call and a success message from a service that saved a draft. To find where the promise diverged from the outcome, an engineer needs to know what the user authorized, which operation ran and which observation justified the final report.

That need for evidence motivates this handbook. We examine the decisions that connect a language model to an environment in which actions have consequences. Some decisions belong in a fixed workflow. Others depend on information that becomes available only as the task unfolds. The engineering question is where to allow discretion and how to recognize when its exercise has exceeded the evidence, authority or resources available.

## Organization

The first three parts follow a task from its definition through model interaction to external action. Parts IV–VI examine the information retained between decisions, the division of work among agents and the runtime that coordinates them. Parts VII and VIII consider evaluation and governance in specific applications. Part IX returns to the implementation and examines how a change can be tested, deployed and reversed. Figure FM-1 shows the relationship between these concerns.

<a id="fig-fm-1"></a>

![The nine parts progress from goals and model interaction through action, memory, coordination and runtime design to evaluation, applications and deployment. Operational evidence feeds back into design.](../images/Yu-FrontMatter-Fig01-EN.svg)

**Fig. FM-1** Organization of the handbook and the feedback from engineering practice to system design

## Evidence and scope

A controlled example can isolate a failure that is difficult to observe in a production trace. A simulation can show how a queue responds to a specified arrival process. Neither tells us how often that failure or workload occurs at a particular organization. Throughout the handbook we distinguish results reported in the literature, constructed examples and measurements made under stated conditions.

The [introduction](reader_guide.md) suggests routes through the material for readers working on a particular system. The appendices collect definitions, measurement conventions, interface examples and operational records that recur across those routes.
