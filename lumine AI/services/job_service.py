import re
from utils import jobs_db, db_lock
from models import load_json, save_json, get_user_file, GROUPS_FILE_TEMPLATE, CHARS_FILE_TEMPLATE, CHATS_FILE_TEMPLATE, CONFIG_FILE_TEMPLATE, CharacterCard
from services.llm_service import get_completion
from services.director import get_turn_order
from services.image_service import generate_image

def run_group_job(job_id, provider, api_key, model_name, group_id, history, user_msg, session_id):
    try:
        groups_data = load_json(get_user_file(GROUPS_FILE_TEMPLATE, session_id), {})
        chars_data = load_json(get_user_file(CHARS_FILE_TEMPLATE, session_id), [])
        characters_db = {c['id']: c for c in chars_data}
        
        group = groups_data.get(group_id)
        if not group:
            jobs_db[job_id]["status"] = "error"
            jobs_db[job_id]["error"] = "Group not found"
            return
            
        char_ids = group['members']
        base_history = list(history)
        user_config = load_json(get_user_file(CONFIG_FILE_TEMPLATE, session_id), {})
        user_name = user_config.get("user_name", "User")
        
        base_history.append({"role": "user", "name": user_name, "content": user_msg})
        characters_info = [{"name": characters_db[cid]['name'], "personality": characters_db[cid].get('personality', '')} for cid in char_ids if cid in characters_db]
                
        jobs_db[job_id]["current_bot"] = "Director (Routing...)"
        turn_order_names = get_turn_order(provider, api_key, model_name, characters_info, base_history, user_msg)
        
        ordered_char_ids = []
        if turn_order_names:
            for name in turn_order_names:
                for cid in char_ids:
                    if cid in characters_db and characters_db[cid]['name'] == name and cid not in ordered_char_ids:
                        ordered_char_ids.append(cid)
                        break
        if not ordered_char_ids: ordered_char_ids = char_ids

        responses = []
        for cid in ordered_char_ids:
            char_dict = characters_db.get(cid)
            if not char_dict: continue
            char = CharacterCard(**char_dict)
            bot_names = [characters_db[c]['name'] for c in char_ids if c in characters_db]
            
            user_persona = user_config.get("user_persona", "")
            sys_prompt = char.get_system_prompt(is_group=True, other_bots=[n for n in bot_names if n != char.name])
            if user_name: sys_prompt += f"The user you are speaking to is named {user_name}. "
            if user_persona: sys_prompt += f"Their persona is: {user_persona}. "

            jobs_db[job_id]["current_bot"] = char.name
            bot_reply = get_completion(provider, api_key, model_name, sys_prompt, base_history, "", current_bot_name=char.name)
            
            if bot_reply and bot_reply.strip() and not bot_reply.startswith("Error:"):
                clean_reply = bot_reply.strip()
                if clean_reply.startswith(f"[{char.name}]:"): clean_reply = clean_reply[len(f"[{char.name}]:"):].strip()
                elif clean_reply.startswith(f"{char.name}:"): clean_reply = clean_reply[len(f"{char.name}:"):].strip()
                    
                scene_image_url = None
                img_match = re.search(r'\[IMG_PROMPT:\s*(.*?)\]', clean_reply, re.DOTALL | re.IGNORECASE)
                if img_match:
                    prompt_text = img_match.group(1).strip()
                    clean_reply = re.sub(r'\[IMG_PROMPT:.*?\]', '', clean_reply, flags=re.DOTALL | re.IGNORECASE).strip()
                    if user_config.get("narrative_gen_enabled"):
                        scene_image_url = generate_image(prompt_text, user_config)
                    
                responses.append({"char_id": char.id, "char_name": char.name, "response": clean_reply, "image_url": char.image_url, "scene_image": scene_image_url})
                base_history.append({"role": "assistant", "name": char.name, "content": clean_reply})
                jobs_db[job_id]["responses"] = list(responses)
            elif bot_reply and bot_reply.startswith("Error:"):
                jobs_db[job_id]["status"] = "error"
                jobs_db[job_id]["error"] = bot_reply
                break
                
        if jobs_db[job_id].get("status") != "error":
            jobs_db[job_id]["status"] = "completed"
            jobs_db[job_id]["responses"] = responses
            with db_lock:
                chats_data = load_json(get_user_file(CHATS_FILE_TEMPLATE, session_id), {})
                if group_id not in chats_data: chats_data[group_id] = {"messages": []}
                chats_data[group_id]["messages"].append({"role": "user", "name": user_name, "content": user_msg})
                for r in responses:
                    msg_data = {"role": "assistant", "name": r['char_name'], "content": r['response']}
                    if r.get('scene_image'): msg_data["scene_image"] = r['scene_image']
                    chats_data[group_id]["messages"].append(msg_data)
                save_json(get_user_file(CHATS_FILE_TEMPLATE, session_id), chats_data)
    except Exception as e:
        jobs_db[job_id]["status"] = "error"
        jobs_db[job_id]["error"] = str(e)

def run_simple_chat_job(jid, prov, key, mod, sys_p, hist, u_msg, cid, cname, sid, u_cfg):
    import openai, anthropic
    from config import PROVIDER_CONFIGS
    from services.image_service import generate_image
    try:
        full_text = ""
        full_history = list(hist)
        full_history.append({"role": "user", "content": u_msg})
        from services.llm_service import format_messages_for_api
        messages = format_messages_for_api(full_history, cname)
        
        if prov == "anthropic":
             if not anthropic: raise Exception("SDK Missing")
             client = anthropic.Anthropic(api_key=key)
             with client.messages.stream(model=mod, system=sys_p, messages=messages, max_tokens=1024) as stream:
                 for text in stream.text_stream:
                     full_text += text
                     jobs_db[jid]["text"] = full_text
        else:
            if not openai: raise Exception("SDK Missing")
            config = PROVIDER_CONFIGS.get(prov)
            client = openai.OpenAI(api_key=key, base_url=config["base_url"])
            sys_msg = [{"role": "system", "content": sys_p}]
            stream = client.chat.completions.create(model=mod, messages=sys_msg + messages, stream=True)
            for chunk in stream:
                if chunk.choices and chunk.choices[0].delta.content:
                    full_text += chunk.choices[0].delta.content
                    jobs_db[jid]["text"] = full_text
                    
        scene_image_url = None
        clean_text = full_text
        img_match = re.search(r'\[IMG_PROMPT:\s*(.*?)\]', clean_text, re.DOTALL | re.IGNORECASE)
        if img_match:
            prompt_text = img_match.group(1).strip()
            clean_text = re.sub(r'\[IMG_PROMPT:.*?\]', '', clean_text, flags=re.DOTALL | re.IGNORECASE).strip()
            if u_cfg.get("narrative_gen_enabled"):
                scene_image_url = generate_image(prompt_text, u_cfg)
                
        jobs_db[jid]["text"] = clean_text
        jobs_db[jid]["scene_image"] = scene_image_url
                    
        if jobs_db[jid]["status"] != "error":
            jobs_db[jid]["status"] = "completed"
            if cid and clean_text.strip():
                with db_lock:
                    chats = load_json(get_user_file(CHATS_FILE_TEMPLATE, sid), {})
                    if cid not in chats: chats[cid] = {"messages": []}
                    msg_data = {"role": "assistant", "content": clean_text, "name": cname}
                    if scene_image_url: msg_data["scene_image"] = scene_image_url
                    chats[cid]["messages"].append(msg_data)
                    save_json(get_user_file(CHATS_FILE_TEMPLATE, sid), chats)
    except Exception as e:
        jobs_db[jid]["status"] = "error"
        jobs_db[jid]["error"] = str(e)