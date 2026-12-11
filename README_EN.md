# <div align="center">OneSkills</div>

> Development workspace working copy. The public release README is based on [`docs/open-source/public_repo_README.md`](docs/open-source/public_repo_README.md). When exported to `oneskills`, it overwrites the public repository root `README.md`.

<p align="center">
  A skills library for AI-native scientific research built around <strong>OneScience</strong>.
</p>

<p align="center">
Reusable skills for <strong>task orchestration</strong>, <strong>resource retrieval</strong>, <strong>expert planning</strong>, <strong>execution</strong>, and <strong>runtime delivery</strong>.
</p>

<p align="center">
  Works with <strong>Claude Code</strong>, <strong>Codex CLI</strong>, <strong>Trae</strong>, <strong>OpenCode</strong>, and other skill-based agents through optional integration adapters.
</p>

---

## What is OneSkills?

`OneSkills` is a research agent skill repository for AI4S (AI for Science) scenarios. The current architecture no longer centers on a fixed linear skill chain. Instead, it organizes research tasks as an extensible **AI Execution OS**:

- `onescience-orchestrator` maintains Task State, understands intent, merges plans, and dispatches execution.
- `type=resource` skills handle resource retrieval, providing knowledge of models, components, data pipelines, applications, workflow plans, and contracts.
- `type=expert` skills handle complex task planning, producing mergeable planner proposals.
- `type=executor` skills handle deterministic execution, returning artifacts, observations, and verification statuses.

Core repository directories:

- `skills/`: OneScience / OneSkills skill packages
- `docs/`: User guides, open-source release documentation, and contribution notes
- `evaluation/`: Skill, code generation, and routing evaluation assets

Version information:

- Root `VERSION`: Current repository release version
- `skills/VERSION`: Skill package version
- `RELEASE_NOTES.md`: Release notes

## Architecture

The current primary entry point is `onescience-orchestrator`. When a user says "Use OneScience / OneSkills" and raises complex research tasks such as paper reproduction, data integration, model development, runtime verification, or remote installation, the orchestrator creates or updates a Task State and enters a loop of resource retrieval, expert planning, execution dispatch, and feedback.

```text
User Research Goal
  -> onescience-orchestrator
       -> type=resource: Recall resource summaries and planning knowledge; materialize missing resources locally
       -> type=expert: Generate domain-specific or task-specific planner proposals
       -> Global Plan: Merge plans, bind resources, select next step
       -> type=executor: Coding, paper reproduction, runtime, installation, analysis, inference, etc.
       -> Task State: Record artifacts / observations, drive next planning round or completion
```

![OneSkills Architecture](OneSkills_Architecture.png)

### Layer 1: Orchestrator

- Skill: `onescience-orchestrator`
- Responsibilities: Initialize project-level `onescience.json`, maintain Task State, invoke resource skills, recognize intent, recall experts, merge Global Plan, dispatch executors step by step
- Boundaries: Does not carry domain-specific knowledge; does not hardcode professional workflows such as paper reproduction, model training, bioinformatics analysis, or CFD simulation

### Layer 2: Resource

- Skill: `onescience-primitives` (knowledge recall), `onescience-resource-fetch` (resource provisioning)
- Responsibilities: the former recalls unified primitive resources from `skills/onescience-primitives/assets/`, including first-party OneScience resources and distilled third-party scientific tools / databases / services; the latter materializes a missing model checkpoint or dataset from ModelScope into the `~/.onescience` unified cache when `intent=provision`, verifies it, and returns a ready-to-use absolute path (SDK -> CLI -> Git LFS degradation, with the outcome recorded in `resource_registry.json` for reuse)
- Coverage: currently `bio`, `cfd`, `climate`, `matchem`, and `general`; `general` carries cross-domain research methods, databases, workflows, and delivery-format primitives
- Common resources: models, components, datapipes, datasets, tools, databases, services, applications, visualization, workflow-planning, contracts, output formats
- Constraint: Callers may only consume `matched_resources[*].content` returned by the resource skill; they may not bypass the resource contract by directly reading assets. The one on-disk exception is `provisioned_resources[*].local_path`, which is a verified on-disk fact (carrying `verification` and `content_digest`) and may be read directly

### Layer 3: Expert

- `onescience-research-workflow`: Research workflow planning expert, covering task families such as meteorology/climate, bioinformatics/proteins, materials/chemistry, and CFD/fluids
- `onescience-data-profile`: Data processing planning expert, producing data processing plans, data contracts, processing steps, and risk notes
- `onescience-experiment-optimization`: Research hypotheses, feedback-driven objectives, experiment evaluation protocols, controls, and follow-up or stopping decisions
- `onescience-model-design`: Architecture design from the current research intent, covering initial and feedback-driven design, interfaces, and weight compatibility
- `onescience-compute-planner`: Compute requirements, duration, and cost estimates

Experts describe professional actions, dependencies, artifacts, and acceptance criteria without selecting or recommending execution skills. The orchestrator dispatches all expert and executor skills.

### Layer 4: Executor

The current execution skills are grouped into five categories:

**Primitive & Capability Governance**
- `onescience-primitive-distiller`: Distills `scientific-agent-skills`, third-party scientific tools, databases, services, datasets, output formats, or workflow knowledge into `onescience-primitives` asset packages

**Coding & Reproduction**
- `onescience-coder`: Step-by-step coding, minimal smoke testing, or static requirement consistency checking
- `onescience-paper-repro`: Paper material acquisition, structured information extraction, reproduction specification and coding task description generation
- `onescience-dataset-builder`: Dataset build wrapper generation, dataset validation, quality checking, and metadata generation

**Runtime & Environment**
- `onescience-runsite`: Runtime site configuration parsing, validation, saving, and reuse; completing the runtime site configuration in `onescience.json`
- `onescience-runtime`: Unified runtime entry point, responsible for discover → preflight → execute → diagnose
- `onescience-installer`: Unified installation/repair entry point, responsible for discover → precheck → install → verify
- `onescience-cli`: Dispatching `onescience` commands in remote SSH / SLURM environments

**Model & Inference**
- `onescience-trainer`: Implements the adopted training plan, checks the training process, and delivers training artifacts
- [`onescience-experiment-evaluation`](skills/onescience-experiment-evaluation/SKILL.md): Evaluates one training experiment against its frozen architecture, training strategy, quality, scientific, efficiency, and stability requirements
- `onescience-infer`: Scientific model inference workflow execution, covering HuggingFace / local checkpoints / project-native runners; supporting meteorology, bioinformatics, materials, fluids, and general research models
- `onescience-parallel`: Pipeline Parallel (PP) / Tensor Parallel (TP) adaptation of PyTorch models

**Platform & Analysis**
- `scnet-chat`: Natural language management of SCNet supercomputing platform jobs, files, accounts, regions, and queues
- `onescience-data-analyzer`: Analyze raw data distributions, missing values, anomalies, and group differences; produce data visualizations and analysis notes
- `onescience-experiment-analyzer`: Analyze existing experiment evaluations through statistical comparisons across runs, error patterns, visualization, and analysis notes; does not score individual experiments, formulate research hypotheses, or make optimization decisions
- [`onescience-report-generator`](skills/onescience-report-generator/SKILL.md): General reports, tables, and attachments; optional evidence compilation and reviewed scientific report rendering, without repeating scoring or statistics
- `onescience-research-review`: Optional independent claim-and-evidence review; does not repeat evaluation, statistics, or optimization planning

The budget ledger is an internal Runtime mode. Evaluation protocol planning belongs to Experiment Optimization. Local activation patching remains an explicit Primitives tool, with no separate interpretation skill or default training stage. See the [architecture and migration notes](docs/diagnosis-driven-training-redesign-analysis.md).

## Runtime Model

`onescience-runtime` is the sole public runtime entry point. It accepts a script path or command, identifies the execution mode, completes pre-run checks, job submission, log synchronization, and basic diagnostics.

Its `reserve`, `settle`, and `snapshot` ledger actions only manage admission, deduplication, accounting, and recovery. They preserve existing storage and locks and do not run preflight or submit jobs.

The runtime phases are fixed as:

```text
discover -> preflight -> execute -> diagnose
```

Supported execution modes:

- `local`: Direct execution in the current environment
- `local_slurm`: Current shell is already on a login node with direct SLURM access
- `remote_slurm`: Access a remote SLURM cluster via SSH
- `remote_direct`: Cloud platform direct connection scenarios, currently used primarily for SCNet routing

Stable runtime backends:

- `slurm_dcu`
- `slurm_gpu`
- `slurm_gpu_multinode_torchrun`
- `slurm_cpu`
- `local_direct_generic`

Stable runtime profiles:

- `remote_slurm_dcu`
- `remote_slurm_gpu`
- `remote_slurm_gpu_multinode_torchrun`
- `remote_slurm_cpu`
- `local_slurm_dcu`
- `local_slurm_gpu`
- `local_direct_python`
- `remote_direct_scnet_mcp`

Public remote channels:

- `ssh_slurm`: `remote_slurm + ssh`
- `scnet_mcp`: `remote_direct + cloud_api`; delegates to `scnet-chat` when SCNet job, file, account, region, queue, or cluster requirements are matched

## Installer Model

`onescience-installer` is the sole public installation/repair entry point. It is responsible for advancing the target environment to a state where it can be handed back to `onescience-runtime` for continued runtime verification.

The installation phases are fixed as:

```text
discover -> precheck -> install -> verify
```

Supported installation intents:

- Fresh install: Create or prepare a OneScience workspace and dependency environment
- Existing environment augmentation: Install domain-specific dependencies into an existing OneScience environment

Stable install profiles:

- `dcu_remote_install_profile`
- `gpu_remote_install_profile`
- `dcu_local_install_profile`
- `gpu_local_install_profile`

Successful installation does not guarantee successful runtime. Only after `verify` passes should the next step be handed to `onescience-runtime`.

## Supported Requests

Typical requests supported by the current architecture:

- "Use OneScience / OneSkills to help me plan this research task"
- "Help me reproduce this paper and generate follow-up coding tasks"
- "Access ERA5 / bioinformatics / materials / CFD data resources and generate processing pipelines"
- "Modify models, complete DataPipes, or implement components based on existing resources"
- "Generate dataset build scripts and validate dataset quality"
- "Install or repair OneScience in a remote GPU / DCU / CPU SLURM environment"
- "Submit this training / inference / data processing script to remote and sync logs"
- "Diagnose whether a run failure is an environment, submission, log, or business script issue"
- "Query jobs, submit tasks, download logs, or manage files in SCNet"
- "Adapt an existing PyTorch model to support PP / TP parallelism"
- "Configure a OneScience runtime site (local / remote SSH / SCNet), completing runtime environment information"

## Installation

### Claude Code

Install via the Claude Code plugin marketplace (recommended):

```text
/plugin marketplace add https://github.com/onescience-ai/oneskills
/plugin install oneskills@oneskills
```

For local development and debugging, clone the repository and use the repository root as the marketplace:

```bash
git clone https://github.com/onescience-ai/oneskills.git
```

```text
/plugin marketplace add ./oneskills
/plugin install oneskills@oneskills
```

### Codex

Install skills via the Codex marketplace (recommended):

```bash
npx codex-marketplace add https://github.com/onescience-ai/oneskills --skills
```

### OpenCode

Follow the instructions in [.opencode/INSTALL.md](.opencode/INSTALL.md) to check out and install from the current repository.

### Trae

Install via the OneScience Copilot VSIX plugin package. In the Trae extension manager, select "Install from VSIX" and choose `onescience-copilot-x.x.x.vsix`.

## Custom Skills

To extend custom skills, it is recommended to first read:

- [`docs/user-guides/extend_domain_experience.md`](docs/user-guides/extend_domain_experience.md)
- [`docs/open-source/custom_skill_contribution.md`](docs/open-source/custom_skill_contribution.md)
- [`docs/open-source/primitive_unification_roadmap.md`](docs/open-source/primitive_unification_roadmap.md)

Recommended extension order:

1. Distill reusable scientific capabilities into `onescience-primitives` when they can be described as primitives, including third-party tools, databases, datasets, services, workflow knowledge, contracts, and output formats.
2. When a task requires complex planning and will be reused, add a new `type=expert` skill.
3. When a capability has stable inputs/outputs, can execute independently, and can return artifacts / observations, add a new `type=executor` skill.
4. Avoid hardcoding domain workflows into `onescience-orchestrator`.

## Optional Integrations

- `.claude-plugin/`: Claude Code plugin metadata and marketplace example
- `.codex-plugin/`: Codex marketplace plugin metadata
- `.opencode/INSTALL.md`: OpenCode installation instructions

When testing locally with Claude Code, add the repository root via `/plugin marketplace add ./oneskills`, not `./oneskills/.claude-plugin`. This ensures that `source: "./"` in the marketplace points to the repository root and installs the full `skills/` directory.

## Project Governance

- `LICENSE`
- `CONTRIBUTING_EN.md`
- `SECURITY_EN.md`
