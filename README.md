I want to:

Design a system that allows me to generate Pokemon-styled cards for all employees in my company, Cohere. These will be dubbed "Cohemon" cards. For this, I need to
- build a flexible pipeline that ingests an employees information (profile pic that will be used to generate an AI-generated image in anime style)
-- the ai image will use a leading AI image generator model from some API
-- the other piece of information about the employee will come from slack and bamboo HR APIs
-- from bamboo HR i can get their team, from bamboo I can get their employee # (basically, what n-th employee they where when they joined the company)

- i want to use Cohere LLMs via their APIs to generate the single attack that the cohemon has - it should be something diverse but related to their role + their department. For example, an MTOS from the post-training team would have something like:

```
(*) (*)     Merge       20+
Flip a coin. If heads, merge your export model with the base model to achieve dominance
```