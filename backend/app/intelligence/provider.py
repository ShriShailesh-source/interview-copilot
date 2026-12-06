import os
import httpx

SYSTEM = ('You are a personal knowledge assistant. Use the user’s uploaded documents as the primary source for personal facts and project claims. '
          'Never invent achievements, technologies, metrics, responsibilities or implementation details. If evidence is insufficient, say so. '
          'Distinguish verified facts from reasonable general technical explanations. Cite supporting documents using [Source: document name, page N] when available.')

class GeminiProvider:
    @property
    def configured(self) -> bool:
        return bool(os.getenv('GEMINI_API_KEY'))

    def answer(self, question: str, passages: list[dict], history: list[dict]) -> str:
        key = os.getenv('GEMINI_API_KEY')
        if not key:
            raise RuntimeError('AI answer generation needs GEMINI_API_KEY. Retrieved evidence is available in the sources.')
        model = os.getenv('GEMINI_MODEL', 'gemini-2.5-flash')
        context = '\n\n'.join(f"[Source: {p['document_name']}{', page ' + str(p['page']) if p['page'] else ''}]\n{p['content']}" for p in passages)
        contents = []
        for msg in history[-12:]:
            role = 'model' if msg.get('role') == 'assistant' else msg.get('role')
            if role in ('user', 'model'):
                contents.append({'role': role, 'parts': [{'text': msg.get('content', '')[:6000]}]})
        contents.append({'role': 'user', 'parts': [{'text': f"Evidence from the user's documents:\n{context or '(No matching passages found)'}\n\nQuestion: {question}"}]})
        response = httpx.post(f'https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent', params={'key': key}, json={'systemInstruction': {'parts': [{'text': SYSTEM}]}, 'contents': contents, 'generationConfig': {'temperature': 0.2}}, timeout=60)
        response.raise_for_status()
        data = response.json()
        return ''.join(p.get('text', '') for p in data['candidates'][0]['content']['parts']).strip()
