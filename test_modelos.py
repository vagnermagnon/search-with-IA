"""Testes locais sem usar chave real e sem consultar a API."""
import io
import json
import unittest
import base64
import threading
import queue
from unittest.mock import patch
from urllib.error import HTTPError

import assistente_estudos as app


def response(data):
    return io.BytesIO(json.dumps(data).encode())


class AlternativasTest(unittest.TestCase):
    def test_captura_envia_so_texto_ocr_ao_gemini(self):
        instance = app.App.__new__(app.App)
        instance.events = queue.Queue()
        with patch.object(app, 'extrair_texto_local', return_value='Quanto e 2+2? A) 3 B) 4'), \
             patch.object(app, 'responder_com_alternativas', return_value='RESPOSTA: B') as request:
            instance.work('fake', app.PROMPT_TELA, imagem=b'png-test', geracao=1,
                          cancelamento=threading.Event())
            self.assertNotIn('imagem', request.call_args.kwargs)
            self.assertIn('Quanto e 2+2?', request.call_args.args[1])
            events = []
            while not instance.events.empty():
                events.append(instance.events.get())
            self.assertEqual(events[-1][0], 'done')

    def test_cancelamento_ocr_nao_consulta_gemini(self):
        instance = app.App.__new__(app.App)
        instance.events = queue.Queue()
        with patch.object(app, 'extrair_texto_local', side_effect=app.ConsultaCancelada), \
             patch.object(app, 'responder_com_alternativas') as request:
            instance.work('fake', app.PROMPT_TELA, imagem=b'png-test', geracao=1,
                          cancelamento=threading.Event())
            request.assert_not_called()

    def test_cancelamento_nao_tenta_proximo_modelo(self):
        cancel = threading.Event()
        def fail(*args, **kwargs):
            cancel.set()
            raise app.ModeloIndisponivel('503')
        with patch.object(app, 'modelos_gratuitos', return_value=['a', 'b']), \
             patch.object(app, 'responder', side_effect=fail) as call:
            with self.assertRaises(app.ConsultaCancelada):
                app.responder_com_alternativas('fake', 'Questao', cancelamento=cancel)
            self.assertEqual(call.call_count, 1)

    def test_cancelamento_descarta_resposta_em_andamento(self):
        cancel = threading.Event()
        def answer(*args, **kwargs):
            cancel.set()
            return 'Resposta antiga'
        with patch.object(app, 'modelos_gratuitos', return_value=['a']), \
             patch.object(app, 'responder', side_effect=answer):
            with self.assertRaises(app.ConsultaCancelada):
                app.responder_com_alternativas('fake', 'Questao', cancelamento=cancel)

    def test_imagem_primeira_consulta_sem_cache(self):
        catalog = {'models': [{'name': 'models/gemini-2.5-flash',
                              'supportedGenerationMethods': ['generateContent']}]}
        answer = {'candidates': [{'content': {'parts': [{'text': 'RESPOSTA CORRETA: A'}]}}]}
        with patch.object(app.urllib.request, 'urlopen',
                          side_effect=[response(catalog), response(answer)]) as fetch:
            result = app.responder_com_alternativas('fake', app.PROMPT_TELA, imagem=b'png-test')
            self.assertIn('RESPOSTA CORRETA: A', result)
            self.assertEqual(fetch.call_count, 2)
            self.assertEqual(fetch.call_args.kwargs['timeout'], app.TEMPO_POR_MODELO_IMAGEM)
            self.assertIsNone(app._ultimo_modelo)
            self.assertEqual(app._ultimo_modelo_imagem, 'gemini-2.5-flash')

    def test_texto_nao_altera_preferencia_da_imagem(self):
        app._cache_modelos = ['gemini-2.5-flash', 'gemini-2.5-pro']
        app._ultimo_modelo = 'gemini-2.5-pro'
        with patch.object(app, 'responder', return_value='OK') as call:
            app.responder_com_alternativas('fake', app.PROMPT_TELA, imagem=b'png-test')
            self.assertEqual(call.call_args.args[1], 'gemini-2.5-flash')

    def test_captura_nao_oculta_painel_no_segundo_monitor(self):
        from unittest.mock import Mock
        app_instance = app.App.__new__(app.App)
        app_instance.busy = False
        app_instance.geracao = 0
        app_instance.botao_parar = Mock()
        app_instance.root = Mock()
        app_instance.status = Mock()
        app_instance.painel = Mock()
        app_instance.painel_sobrepoe_principal = Mock(return_value=False)
        app_instance.capturar()
        app_instance.painel.withdraw.assert_not_called()
        app_instance.root.after.assert_called_once_with(200, app_instance.enviar_captura)

    def test_captura_oculta_painel_sobre_a_questao(self):
        from unittest.mock import Mock
        app_instance = app.App.__new__(app.App)
        app_instance.busy = False
        app_instance.geracao = 0
        app_instance.botao_parar = Mock()
        app_instance.root = Mock()
        app_instance.status = Mock()
        app_instance.painel = Mock()
        app_instance.painel_sobrepoe_principal = Mock(return_value=True)
        app_instance.capturar()
        app_instance.painel.withdraw.assert_called_once()

    def test_monitores_esquerda_direita_e_intersecao(self):
        principal = (0, 0, 1920, 1080)
        self.assertFalse(app.retangulos_sobrepostos((-1000, 0, -100, 700), principal))
        self.assertFalse(app.retangulos_sobrepostos((1920, 0, 2500, 700), principal))
        self.assertTrue(app.retangulos_sobrepostos((-100, 0, 500, 700), principal))

    def test_imagem_no_corpo_da_requisicao(self):
        result = {'candidates': [{'content': {'parts': [{'text': 'Alternativa A'}]}}]}
        with patch.object(app.urllib.request, 'urlopen', return_value=response(result)) as call:
            app.responder('fake', 'gemini-2.5-flash', app.PROMPT_TELA, imagem=b'imagem-teste')
            body = json.loads(call.call_args.args[0].data)
            image = body['contents'][0]['parts'][1]['inlineData']
            self.assertEqual(image['mimeType'], 'image/png')
            self.assertEqual(base64.b64decode(image['data']), b'imagem-teste')

    def test_captura_apenas_principal_em_memoria(self):
        from PIL import Image
        with patch('PIL.ImageGrab.grab', return_value=Image.new('RGB', (10, 10))) as grab:
            data = app.capturar_tela_principal()
            grab.assert_called_once_with(all_screens=False)
            self.assertTrue(data.startswith(b'\x89PNG'))

    def test_imagem_exclui_gemma_e_preserva_imagem_no_fallback(self):
        models = ['gemma-4-test', 'gemini-2.5-flash', 'gemini-2.5-pro']
        with patch.object(app, 'modelos_gratuitos', return_value=models), \
             patch.object(app, 'responder', side_effect=[app.ModeloIndisponivel('503'), 'OK']) as call:
            app.responder_com_alternativas('fake', app.PROMPT_TELA, imagem=b'teste')
            self.assertEqual(call.call_count, 2)
            self.assertEqual(call.call_args_list[0].args[1], 'gemini-2.5-flash')
            self.assertEqual(call.call_args_list[1].kwargs['imagem'], b'teste')

    def setUp(self):
        app._cache_modelos = None
        app._ultimo_modelo = None
        app._ultimo_modelo_imagem = None

    def test_reutiliza_modelo_e_descoberta(self):
        with patch.object(app, 'modelos_gratuitos', return_value=['a', 'b']) as discovery, \
             patch.object(app, 'responder', side_effect=[app.ModeloIndisponivel('503'), 'OK', 'OK']) as call:
            app.responder_com_alternativas('fake', 'Primeira')
            app.responder_com_alternativas('fake', 'Segunda')
            self.assertEqual(discovery.call_count, 1)
            self.assertEqual(call.call_args.args[1], 'b')

    def test_descoberta_exclui_pago_e_pagina(self):
        first = {'models': [
            {'name': 'models/gemini-4-carbon', 'supportedGenerationMethods': ['generateContent']},
            {'name': 'models/gemini-2.5-flash', 'supportedGenerationMethods': ['generateContent']},
        ], 'nextPageToken': 'next'}
        second = {'models': [
            {'name': 'models/gemma-4-test', 'supportedGenerationMethods': ['generateContent']},
            {'name': 'models/gemma-4-embedding', 'supportedGenerationMethods': ['embedContent']},
        ]}
        with patch.object(app.urllib.request, 'urlopen', side_effect=[response(first), response(second)]):
            self.assertEqual(app.modelos_gratuitos('fake'), ['gemini-2.5-flash', 'gemma-4-test'])

    def test_tenta_proximo_e_para_no_sucesso(self):
        with patch.object(app, 'modelos_gratuitos', return_value=['a', 'b', 'c']), \
             patch.object(app, 'responder', side_effect=[app.ModeloIndisponivel('503'), 'Resposta']) as call:
            self.assertEqual(app.responder_com_alternativas('fake', 'Questao'), 'Resposta\n\nModelo: b')
            self.assertEqual(call.call_count, 2)

    def test_tenta_todos_e_resume_falhas(self):
        with patch.object(app, 'modelos_gratuitos', return_value=['a', 'b']), \
             patch.object(app, 'responder', side_effect=app.ModeloIndisponivel('429')) as call:
            with self.assertRaisesRegex(ValueError, 'a: 429'):
                app.responder_com_alternativas('fake', 'Questao')
            self.assertEqual(call.call_count, 2)

    def test_erro_de_chave_interrompe(self):
        with patch.object(app, 'modelos_gratuitos', return_value=['a', 'b']), \
             patch.object(app, 'responder', side_effect=ValueError('Chave invalida')) as call:
            with self.assertRaisesRegex(ValueError, 'Chave invalida'):
                app.responder_com_alternativas('fake', 'Questao')
            self.assertEqual(call.call_count, 1)

    def test_status_que_permite_alternativa(self):
        for status in (404, 429, 500, 502, 503, 504):
            with self.subTest(status=status), patch.object(app.urllib.request, 'urlopen',
                    side_effect=HTTPError('https://example.invalid', status, 'test', {}, None)):
                with self.assertRaises(app.ModeloIndisponivel):
                    app.responder('fake', 'gemini-2.5-flash', 'Questao')

    def test_gemma_sem_system_instruction(self):
        result = {'candidates': [{'content': {'parts': [{'text': 'Resposta'}]}}]}
        with patch.object(app.urllib.request, 'urlopen', return_value=response(result)) as call:
            self.assertEqual(app.responder('fake', 'gemma-4-test', 'Questao'), 'Resposta')
            body = json.loads(call.call_args.args[0].data)
            self.assertNotIn('systemInstruction', body)

    def test_falha_descoberta_usa_lista_conferida(self):
        with patch.object(app.urllib.request, 'urlopen', side_effect=TimeoutError):
            self.assertEqual(app.modelos_gratuitos('fake'), list(app.MODELOS_GRATUITOS))


if __name__ == '__main__':
    unittest.main()
