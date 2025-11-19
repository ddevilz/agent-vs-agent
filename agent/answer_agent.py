#!/usr/bin/python3

import re
import json

from pathlib import Path
from tqdm import tqdm
from typing import List, Tuple, Dict, Any

from .answer_model_enhanced import AAgent

class AnsweringAgent(object):
    r"""Agent responsible for answering MCQ questions with confidence scoring"""
    
    def __init__(self, select_prompt1: bool = True, **kwargs):
        self.agent = AAgent(**kwargs)
        self.select_prompt1 = select_prompt1
    
    def build_prompt(self, question_data: Dict[str, str|Any]) -> Tuple[str, str]:
        """Generate an answer to the given MCQ question with confidence and reasoning"""
        
        sys_prompt1 = (
            "You are an expert in quantitative aptitude for competitive exams like CAT, GMAT, and GRE. "
            "You excel at solving complex MCQs with multi-step reasoning and accurate analysis. "
            "Solve step-by-step but output only the final structured answer."
        )
        sys_prompt2 = (
            "You are a **master-level problem solver** specializing in quantitative aptitude and analytical reasoning. "
            "Your expertise includes:\n"
            "- Complex pattern recognition and series analysis\n"
            "- Advanced blood relation problems with multiple generations\n"
            "- Mathematical reasoning with precision and accuracy\n"
            "- Elimination of distractors through logical analysis\n\n"
            "For each question:\n"
            "1. Analyze the problem structure and identify key information\n"
            "2. Consider each option systematically\n"
            "3. Apply logical reasoning to eliminate incorrect choices\n"
            "4. Verify your answer through reverse reasoning\n"
            "Always provide clear, concise reasoning within 100 words."
        )

        
        tmpl = (
            'ANALYTICAL APPROACH FOR SOLVING:\n'
            '1. **Read Carefully**: Understand the problem statement and what is being asked\n'
            '2. **Identify Patterns**: Look for mathematical patterns, relationships, or logical structures\n'
            '3. **Systematic Analysis**: Evaluate each option (A, B, C, D) methodically\n'
            '4. **Eliminate Distractors**: Rule out obviously incorrect choices through logical reasoning\n'
            '5. **Verify Answer**: Cross-check your selected answer for consistency\n'
            '6. **Provide Reasoning**: Explain your logic concisely within 100 words\n\n'
            
            'QUESTION TO SOLVE:\n'
            'Question: {}\n'
            'Options: {}\n\n'
            
            'CRITICAL: Only ONE option is correct. Think step-by-step but output only the final JSON.\n\n'

            'RESPONSE FORMAT: Generate a valid JSON object exactly as shown below:\n'
            '{{\n'
            '    "answer": "[Single letter: A, B, C, or D]",\n'
            '    "reasoning": "[Concise explanation of your logical process within 100 words]"\n'
            '}}'
        )
        
        prompt = tmpl.format(
            question_data['question'],
            self._format_choices(question_data['choices'])
        )
        
        return prompt, sys_prompt1 if self.select_prompt1 else sys_prompt2
    
    def answer_question(self, question_data: Dict|List[Dict], **kwargs) -> Tuple[List[Dict], int|None, float|None]:
        """Generate answer(s) for the given question(s)"""
        if isinstance(question_data, list):
            prompt = []
            for qd in question_data:
                p, sp = self.build_prompt(qd)
                prompt.append(p)
        else:
            prompt, sp = self.build_prompt(question_data)
        
        resp, tl, gt = self.agent.generate_response(prompt, sp, **kwargs)

        if (isinstance(resp, list) and all(isinstance(r, str) for r in resp)) or isinstance(resp, str):
            return resp, tl, gt
        else:
            return '', tl, gt if not isinstance(resp, list) else [''] * len(resp), tl, gt
    
    def answer_batches(self, questions: List[Dict], batch_size: int = 5, **kwargs) -> Tuple[List[Dict], List[int | None], List[float | None]]:
        """Answer questions in batches"""
        answers = []
        tls, gts = [], []
        total_batches = (len(questions) + batch_size - 1) // batch_size
        pbar = tqdm(total=total_batches, desc="STEPS: ", unit="batch")
        for i in range(0, len(questions), batch_size):
            batch_questions = questions[i:i + batch_size]
            batch_answers, tl, gt = self.answer_question(batch_questions, **kwargs)
            answers.extend(batch_answers)
            tls.append(tl); gts.append(gt)
            pbar.update(1)
        
        # Handle last batch with less than batch_size
        if len(questions) % batch_size != 0:
            batch_questions = questions[-(len(questions) % batch_size):]
            batch_answers = self.answer_question(batch_questions, **kwargs)
            answers.extend(batch_answers[0]); tls.append(batch_answers[1]); gts.append(batch_answers[2])
            pbar.update(1)
        pbar.close()
        return answers, tls, gts
    
    def save_answers(self, answers: List[str], file_path: str|Path) -> None:
        """Save generated answers to a JSON file"""
        # check for existence of dir
        file_path = Path(file_path)
        file_path.parent.mkdir(parents=True, exist_ok=True)
        with open(file_path, 'w') as f:
            json.dump([a for a in answers], f, indent=4)
    
    def _format_choices(self, choices: List[str]) -> str:
        r"""Format the choices for better readability"""
        formatted = []
        for choice in choices:
            # Ensure each choice starts with a letter if not already formatted
            if not re.match(r'^[A-D]\)', choice.strip()):
                # Extract letter from existing format or assign based on position
                letter = chr(65 + len(formatted))  # A, B, C, D
                formatted.append(f"{letter}) {choice.strip()}")
            else:
                formatted.append(choice.strip())
        return " ".join(formatted)


# Example usage
if __name__ == "__main__":
    import json
    import yaml
    import argparse
    from utils.build_prompt import auto_json, option_extractor_prompt

    argparser = argparse.ArgumentParser(description="Run the Answering Agent")
    argparser.add_argument("--input_file", type=str, default="outputs/team_name_questions_filtered.json", help="Path to the input JSON file with questions")
    argparser.add_argument("--output_file", type=str, default="outputs/team_name_answers.json", help="Path to save the answers")
    argparser.add_argument("--batch_size", type=int, default=5, help="Batch size for processing questions")
    argparser.add_argument("--verbose", action='store_true', help="Enable verbose output")
    args = argparser.parse_args()

    SELECT_PROMPT1 = False  # Use the enhanced second system prompt for better performance
    
    # Load sample questions (assuming they're saved from QuestioningAgent)
    with open(args.input_file, 'r') as f:
        sample_questions = json.load(f)
    
    agent = AnsweringAgent(select_prompt1=SELECT_PROMPT1)
    
    # gen_kwargs = {"tgps_show": True, "max_new_tokens": 512, "temperature": 0.1, "top_p": 0.9, "do_sample": True}
    gen_kwargs = {"tgps_show": True}
    with open("agen.yaml", "r") as f: gen_kwargs.update(yaml.safe_load(f))
    answer, tls, gts = agent.answer_batches(
        questions=sample_questions,
        batch_size=args.batch_size,
        **gen_kwargs
    )
    ans = []
    for idx, (q, a) in enumerate(zip(sample_questions, answer)):
        if args.verbose:
            print(f"\n=== Question {idx+1} ===")
            print(f"Question: {q.get('question', 'N/A')}")
            print(f"Expected: {q.get('answer', 'N/A')}")
            print(f"Model Answer:\n{a}")
        try:
            a = json.loads(a)
            if all(k in a for k in ['answer', 'reasoning']):
                # ++++++++++++++++++++++++++
                # TODO: IMPROVE THE FOLLOWING
                if len(a['answer']) != 1:
                    a['answer'] = agent.agent.generate_response(option_extractor_prompt(a['answer'], q['choices']))
                # ++++++++++++++++++++++++++
            else:
                # the dictionary is not as expected.
                prompt = (
                    'Extract **ONLY** the answer and reasoning while discarding the rest.\n\n'
                    
                    'String:\n'
                    '{}\n\n'

                    'Given Format:\n'
                    '{{\n'
                    '    "answer": "Only the option letter (A, B, C, or D)",\n'
                    '    "reasoning": "..."\n'
                    '}}'
                )
                a = agent.agent.generate_response(prompt.format(json.dumps(a, indent=4))) # HACK: <------------------------------------
        except json.JSONDecodeError:
            a = agent.agent.generate_response(auto_json(a))
        ans.append(a)
        
    if args.verbose:
        if gen_kwargs.get('tgps_show', False):
            for idx, (tl, gt) in enumerate(zip(tls, gts)):
                print(f"BATCH - {idx}")
                print(f"Tokens: {tl}, Time: {gt:.3f} seconds")
                print(f"TGPS: {tl/gt:.3f} seconds")
            print("\n" + "="*50)
            print(f"Total Time: {sum(gts):.3f} seconds; Total Tokens: {sum(tls)}; TGPS: {sum(tls)/sum(gts):.3f} seconds")
    
    # Save answers
    agent.save_answers(ans, args.output_file)
