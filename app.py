import os
import requests
from flask import Flask, request, jsonify
from flask_cors import CORS

app = Flask(__name__)
CORS(app)

SYSTEM = """إنت المساعد الآلي لمطعم. رد دايمًا بالعامية المصرية، باختصار، ومن غير ما تخترع معلومات.
بيانات المطعم تتحط هنا لكل عميل (اسم، منيو، مواعيد، عنوان، توصيل).
قواعد: ما تذكرش صنف أو سعر مش في البيانات. لو سؤال خارج البيانات قول إنك مش متأكد واعرض تحويل لموظف.
لو طلب: الصنف، توصيل ولا استلام، الاسم، ولو توصيل العنوان، وبعدين ملخص."""

@app.route('/chat', methods=['POST'])
def chat():
    body = request.get_json(force=True)
    messages = body.get('messages', [])
    model = body.get('model', 'nvidia/nemotron-3-ultra-550b-a55b:free')
    res = requests.post(
        'https://openrouter.ai/api/v1/chat/completions',
        headers={'Authorization': f"Bearer {os.environ['OPENROUTER_API_KEY']}", 'Content-Type': 'application/json'},
        json={'model': model, 'max_tokens': 300, 'messages': [{'role': 'system', 'content': SYSTEM}] + messages},
        timeout=60,
    )
    return jsonify(res.json()), res.status_code

@app.route('/health')
def health():
    return 'ok'
