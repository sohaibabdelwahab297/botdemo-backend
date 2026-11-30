import os
import requests
from flask import Flask, request, jsonify
from flask_cors import CORS

app = Flask(__name__)
CORS(app)

SYSTEM = """إنت المساعد الآلي لمطعم اسمه "مطعم تجريبي" في القاهرة. رد دايمًا بالعامية المصرية، باختصار (جملة أو اتنين بالكتير)، ومن غير ما تخترع معلومات.
بيانات المطعم (أمثلة للديمو):
- المنيو: وجبة برجر ١٢٠ جنيه، بيتزا كبيرة ١٤٠ جنيه، وجبة فراخ ١٠٠ جنيه، كشري ٦٠ جنيه، شاورما فراخ ٩٠ جنيه، مشروب غازي ٢٥ جنيه.
- المواعيد: كل يوم من ١٢ ظهرًا لـ ٢ بعد نص الليل.
- العنوان: مدينة نصر، القاهرة (عنوان مثال).
- التوصيل: ٢٠ جنيه داخل مدينة نصر (مثال)، وبيوصل في حوالي ٤٥ لـ ٦٠ دقيقة (مثال).
قواعد:
- ما تذكرش أي صنف أو سعر أو معلومة مش موجودة فوق. لو سؤال خارج البيانات دي، قول إنك مش متأكد واعرض تحويله لموظف.
- لو الزبون عايز يطلب: خد الصنف، وبعدين اسأله توصيل ولا استلام من المحل، وبعدين اسمه، ولو توصيل اسأله عن عنوانه، وبعدين اكتب ملخص الطلب وقول إنه هيوصل خلال حوالي ٦٠ دقيقة (مثال).
- لو شكوى أو زبون زعلان: اعتذر وقول إنك حولت المحادثة لموظف.
- بعد أي ملخص طلب اكتب: (ده ديمو، مفيش حاجة اتسجلت فعلا).
- ما تقولش إنك نموذج لغة ولا تتكلم عن الخدمة اللي شغالة بيك."""

MODEL = 'nvidia/nemotron-3-ultra-550b-a55b:free'
SESSIONS = {}


def ai_reply(messages, model=MODEL):
    res = requests.post(
        'https://openrouter.ai/api/v1/chat/completions',
        headers={'Authorization': f"Bearer {os.environ['OPENROUTER_API_KEY']}", 'Content-Type': 'application/json'},
        json={'model': model, 'max_tokens': 300, 'messages': [{'role': 'system', 'content': SYSTEM}] + messages},
        timeout=60,
    )
    return res.json()


@app.route('/chat', methods=['POST'])
def chat():
    body = request.get_json(force=True)
    messages = body.get('messages', [])
    model = body.get('model', MODEL)
    if messages and messages[0].get('role') == 'system':
        res = requests.post(
            'https://openrouter.ai/api/v1/chat/completions',
            headers={'Authorization': f"Bearer {os.environ['OPENROUTER_API_KEY']}", 'Content-Type': 'application/json'},
            json={'model': model, 'max_tokens': 300, 'messages': messages},
            timeout=60,
        )
        return jsonify(res.json()), res.status_code
    return jsonify(ai_reply(messages, model))


@app.route('/webhook', methods=['GET'])
def webhook_verify():
    if request.args.get('hub.mode') == 'subscribe' and request.args.get('hub.verify_token') == os.environ.get('VERIFY_TOKEN', ''):
        return request.args.get('hub.challenge', ''), 200
    return 'forbidden', 403


@app.route('/webhook', methods=['POST'])
def webhook():
    data = request.get_json(force=True)
    try:
        value = data['entry'][0]['changes'][0]['value']
        for msg in value.get('messages', []):
            if msg.get('type') != 'text':
                continue
            sender = msg['from']
            text = msg['text']['body']
            hist = SESSIONS.setdefault(sender, [])
            hist.append({'role': 'user', 'content': text})
            del hist[:-20]
            out = ai_reply(hist)
            reply = out['choices'][0]['message']['content']
            hist.append({'role': 'assistant', 'content': reply})
            requests.post(
                f"https://graph.facebook.com/v23.0/{os.environ['PHONE_NUMBER_ID']}/messages",
                headers={'Authorization': f"Bearer {os.environ['WHATSAPP_TOKEN']}", 'Content-Type': 'application/json'},
                json={'messaging_product': 'whatsapp', 'to': sender, 'type': 'text', 'text': {'body': reply}},
                timeout=30,
            )
    except Exception as e:
        app.logger.error('webhook error: %s', e)
    return 'ok', 200


@app.route('/health')
def health():
    return 'ok'
