import json
import re
from services.llm_service import get_completion

def get_turn_order(provider, api_key, model_name, characters_info, history, user_msg):
    context_history = history[:-1] if len(history) > 1 else []
    recent_history = context_history[-6:] if len(context_history) > 6 else context_history
    
    hist_text = "\n".join([f"{m.get('name', m.get('role', 'Unknown'))}: {m.get('content', '')}" for m in recent_history])
    chars_text = "\n".join([f"- {c['name']}: {c.get('personality', 'No personality defined')}" for c in characters_info])
    
    available_names = [c['name'] for c in characters_info]
    
    sys_prompt = (
        "You are the Director of a group chat. Output ONLY a JSON array of character names for speaking order.\n"
        "STRICT PRIORITY RULES:\n"
        "1. HIGHEST PRIORITY: The character who receives an EXPLICIT COMMAND, QUESTION, or DIRECTIVE.\n"
        "2. SECONDARY: A character mentioned as an OPENING ADDRESS or INTERJECTION.\n"
        "3. TERTIARY: Characters relevant to the topic or likely to interrupt based on personality.\n"
        "4. Use EXACT names from the provided list. Include ALL characters.\n"
        "5. Return ONLY valid JSON array. No markdown, no explanation.\n"
    )
    
    user_prompt = (
        f"Available Characters (EXACT names): {available_names}\n\n"
        f"Character Details:\n{chars_text}\n\n"
        f"Recent conversation:\n{hist_text}\n\n"
        f"User's new message:\n\"{user_msg}\"\n\n"
        "Apply STRICT PRIORITY RULES. Who speaks first? (JSON array only):"
    )
    
    raw_output = get_completion(provider, api_key, model_name, sys_prompt, [], user_prompt)
    
    if not raw_output or raw_output.startswith("Error:"): return None
        
    raw_output = raw_output.replace("```json", "").replace("```", "").strip()
    match = re.search(r'\[.*?\]', raw_output, re.DOTALL)
    if match:
        try:
            order = json.loads(match.group(0))
            if isinstance(order, list) and all(isinstance(x, str) for x in order):
                valid_order = [name for name in order if name in available_names]
                for name in available_names:
                    if name not in valid_order: valid_order.append(name)
                return valid_order
        except json.JSONDecodeError: pass
    return None