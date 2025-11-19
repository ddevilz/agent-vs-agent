# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

This is the **AMD AI Premier League (AAIPL)** - a competitive AI challenge featuring agent-vs-agent battles. Teams build two specialized agents:
- **Q-Agent**: Generates challenging multiple-choice questions on quantitative aptitude
- **A-Agent**: Answers multiple-choice questions with reasoning

The competition uses a cricket-like scoring system with 1v1 knockout tournaments.

## Core Technologies

- **Python 3.12** with PyTorch and Transformers (Hugging Face)
- **Base Models**: Qwen-3-4B (Q-Agent), Llama-3.2-3B-Instruct (A-Agent)
- **Training**: SFT (Supervised Fine-Tuning) and GRPO (Group Relative Policy Optimization)
- **Model Adaptation**: LoRA for efficient fine-tuning
- **Libraries**: TRL (Transformer Reinforcement Learning), Weights & Biases

## Common Commands

### Environment Setup
```bash
pip install -r default_requirements.txt
```

### Running Agents
```bash
# Generate questions (200 questions in batches of 5)
python -m agents.question_agent --num_questions 200 --output_file outputs/questions.json --batch_size 5

# Generate answers
python -m agents.answer_agent --input_file outputs/questions_filtered.json --output_file outputs/answers.json --batch_size 5
```

### Training Models
```bash
# Supervised Fine-Tuning
python -m tutorial.trainer --training_type sft --mode train --num_train_epochs 3 --per_device_train_batch_size 4

# GRPO Reinforcement Learning
python -m tutorial.trainer --training_type grpo --mode train --num_train_epochs 2 --per_device_train_batch_size 2

# Inference comparison
python -m tutorial.trainer --training_type sft --mode inference
```

## Architecture

### Agent Components (`/agents/`)
- `question_agent.py` - Question generation orchestrator with batch processing
- `question_model.py` - Qwen-3-4B model wrapper
- `answer_agent.py` - Answer generation with confidence scoring
- `answer_model.py` - Llama-3.2-3B model wrapper

### Training Infrastructure (`/tutorial/`)
- `trainer.py` - Unified trainer supporting SFT and GRPO
- Jupyter notebooks for training demonstrations
- Model comparison utilities

### Key Pipelines

**Question Generation**:
1. Random topic selection from `assets/topics.json`
2. Advanced prompt engineering with in-context learning
3. Batch processing with format validation
4. Oracle validation for correctness

**Answer Generation**:
1. Question parsing from Q-agent output
2. Multi-prompt reasoning strategies
3. Confidence-based answer selection
4. JSON format compliance

## Performance Constraints

- **Time Limits**: 10s per question, 6s per answer
- **Token Limits**: 1024 tokens maximum per response
- **Format Requirements**: Minimum 40% valid questions to avoid disqualification
- **Batch Efficiency**: ~100 questions in 17 minutes, ~100 answers in 10 minutes

## Configuration Files

- `qgen.yaml` / `agen.yaml` - Generation parameters
- `assets/topics.json` - Question topics (Series/Patterns, Blood Relations)
- Training configs embedded in trainer arguments

## Development Workflow

1. **Model Setup**: Load base Qwen/Llama models
2. **Data Prep**: Create domain-specific training datasets
3. **Fine-tuning**: Apply SFT then optionally GRPO training
4. **Prompt Engineering**: Optimize system prompts and examples
5. **Validation**: Test format compliance and answer accuracy
6. **Competition**: Submit for tournament evaluation

## Important Notes

- Both agents must output strict JSON format with validation
- Q-Agent uses `enable_thinking=False` mode for Qwen-3-4B
- Training uses LoRA adapters for memory efficiency
- Competition scoring combines question difficulty and answer accuracy
- Oracle system validates question correctness and solvability