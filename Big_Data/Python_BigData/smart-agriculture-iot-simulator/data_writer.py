import json

def append_to_jsonl(filename, data):
    with open(filename, 'a', encoding='utf-8') as f:
        f.write(json.dumps(data) + "\n")
