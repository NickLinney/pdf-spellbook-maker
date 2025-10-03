# AI ACKNOWLEDGEMENT

This document provides acknowledgement of the AI tools used in the development of this repository, and clarifies their role within a human-led software design process.

---

## LLM Tools Utilized

- **OpenAI ChatGPT (GPT-5 family of models)**  
  Accessed through the ChatGPT web interface.  
  Multiple iterations of the model were engaged, including GPT-5 auto variants and GPT-5 chat mode.  

- **Interface**  
  - Web browser access via the ChatGPT platform.  
  - Markdown-compatible outputs used for direct integration into project documentation.  

---

## Pattern of Guidance

The development process was **human-designed and human-led**, with the LLMs serving as structured assistants.  
The guiding pattern included:

1. **Problem Definition**  
   - Initiated with a **Business Need** document to clarify the functional requirements.  
   - Extended into a **Product Plan** outlining the proposed solution and constraints.

2. **Iterative Collaboration**  
   - The LLM was prompted with precise, structured requests for code generation, documentation drafting, and design artifacts.  
   - Outputs were validated, tested, and refined by the human designer before acceptance.  
   - Iterative adjustments were prompted to address specific technical outcomes (e.g., duplex alignment, page rotation, cut marks).

3. **Documentation Support**  
   - Prompts were also used to generate and refine repository artifacts (`README.md`, `CHANGELOG.md`, `VERSIONING.md`, `METHODOLOGY.md`).  
   - The LLM acted as a drafting assistant, while the human author maintained oversight and final editorial control.

---

## Prompting Volume

- Approximate number of prompts utilized: **20–30 discrete interactions** for the CLI tool and its associated documentation.  
- Each prompt was designed with **high specificity** (defining expected features, flags, documentation standards, and output format).  
- This structured prompting reduced ambiguity and maintained continuity across iterations.

---

## Model Versions

- **Primary Model**: GPT-5 (current generation at time of development).  
- **Modes Used**:  
  - *gpt-5-auto* for iterative technical development.  
  - *gpt-5* for structured document drafting.  
  - Occasional *instant* or *research* variants for fast checks or retrieval.  

---

## Statement of Human-Led Effort

This CLI tool is a **human-designed product built in collaboration with LLM tools**.  
While LLMs were employed as drafting assistants for code and documentation, the overall architecture, methodology, validation, and integration were directed and executed by **Nicholas Linney**.  

The LLMs provided value as accelerators for specific tasks (e.g., generating code scaffolding, formalizing documentation), but the resulting repository reflects a **human-led effort** with deliberate application of software development lifecycle (SDLC) principles.

---