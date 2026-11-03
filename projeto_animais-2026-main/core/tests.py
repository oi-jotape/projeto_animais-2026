from django.test import TestCase, Client
from django.urls import reverse
from django.contrib.auth.models import User
from .models import Animal, VolunteerOpportunity, AdoptionRequest, VolunteerSubscription


class AjaxAdoptionTests(TestCase):
    def setUp(self):
        self.client = Client()
        self.animal = Animal.objects.create(
            name='Pipoca',
            species='Cachorro',
            age='2 anos',
            description='Muito dócil e brincalhão.'
        )
        self.url = reverse('core:animal_adopt', kwargs={'pk': self.animal.pk})

    def test_adoption_ajax_success(self):
        """Testa o envio de solicitação de adoção com dados válidos via AJAX (status 200 e gravação no SQLite)."""
        data = {
            'name': 'Maria da Silva',
            'email': 'maria@exemplo.com',
            'phone': '(11) 98765-4321',
            'reason': 'Tenho uma casa com quintal e muito carinho para dar.'
        }
        response = self.client.post(
            self.url,
            data=data,
            headers={'x-requested-with': 'XMLHttpRequest'}
        )
        self.assertEqual(response.status_code, 200)
        json_data = response.json()
        self.assertTrue(json_data['success'])
        self.assertIn('enviado', json_data['message'])

        # Verifica se gravou no banco de dados SQLite
        request_obj = AdoptionRequest.objects.get(pk=json_data['id'])
        self.assertEqual(request_obj.name, 'Maria da Silva')
        self.assertEqual(request_obj.animal, self.animal)
        self.assertEqual(request_obj.status, 'Pendente')

    def test_adoption_ajax_validation_error(self):
        """Testa o envio com campos inválidos via AJAX (deve retornar 400 com dicionário de erros)."""
        data = {
            'name': '',
            'email': 'email-invalido',
            'phone': '',
            'reason': ''
        }
        response = self.client.post(
            self.url,
            data=data,
            headers={'x-requested-with': 'XMLHttpRequest'}
        )
        self.assertEqual(response.status_code, 400)
        json_data = response.json()
        self.assertFalse(json_data['success'])
        self.assertIn('errors', json_data)
        self.assertIn('name', json_data['errors'])
        self.assertIn('email', json_data['errors'])
        self.assertIn('phone', json_data['errors'])
        self.assertIn('reason', json_data['errors'])

        # Garante que nenhum registro foi criado
        self.assertEqual(AdoptionRequest.objects.count(), 0)

    def test_adoption_ajax_not_found(self):
        """Testa requisição para um animal inexistente via AJAX (deve retornar 404)."""
        not_found_url = reverse('core:animal_adopt', kwargs={'pk': 9999})
        response = self.client.post(
            not_found_url,
            data={'name': 'Carlos'},
            headers={'x-requested-with': 'XMLHttpRequest'}
        )
        self.assertEqual(response.status_code, 404)
        json_data = response.json()
        self.assertFalse(json_data['success'])

    def test_adoption_traditional_post_fallback(self):
        """Testa compatibilidade: submissão POST tradicional redireciona normalmente."""
        data = {
            'name': 'João Pereira',
            'email': 'joao@exemplo.com',
            'phone': '(11) 91234-5678',
            'reason': 'Amo animais.'
        }
        response = self.client.post(self.url, data=data)
        self.assertEqual(response.status_code, 302)
        self.assertRedirects(response, reverse('core:index'))
        self.assertEqual(AdoptionRequest.objects.count(), 1)


class AjaxVolunteerTests(TestCase):
    def setUp(self):
        self.client = Client()
        self.opportunity = VolunteerOpportunity.objects.create(
            title='Passeador de Cães',
            schedule='Sábados de manhã',
            description='Passear com cães do abrigo.'
        )
        self.url = reverse('core:volunteer_subscribe', kwargs={'pk': self.opportunity.pk})

    def test_volunteer_subscribe_ajax_success(self):
        """Testa inscrição de voluntariado com dados válidos via AJAX (status 200 e gravação no SQLite)."""
        data = {
            'name': 'Ana Paula',
            'email': 'ana@exemplo.com',
            'phone': '(84) 99887-6655',
            'message': 'Disponível aos sábados.'
        }
        response = self.client.post(
            self.url,
            data=data,
            headers={'x-requested-with': 'XMLHttpRequest'}
        )
        self.assertEqual(response.status_code, 200)
        json_data = response.json()
        self.assertTrue(json_data['success'])

        # Verifica se salvou no banco
        sub = VolunteerSubscription.objects.get(pk=json_data['id'])
        self.assertEqual(sub.name, 'Ana Paula')
        self.assertEqual(sub.opportunity, self.opportunity)
        self.assertEqual(sub.status, 'Pendente')

    def test_volunteer_subscribe_ajax_validation_error(self):
        """Testa envio de inscrição com campos vazios via AJAX (status 400)."""
        data = {
            'name': '',
            'email': 'email-invalido',
            'phone': '',
            'message': ''
        }
        response = self.client.post(
            self.url,
            data=data,
            headers={'x-requested-with': 'XMLHttpRequest'}
        )
        self.assertEqual(response.status_code, 400)
        json_data = response.json()
        self.assertFalse(json_data['success'])
        self.assertIn('errors', json_data)
        self.assertEqual(VolunteerSubscription.objects.count(), 0)

    def test_volunteer_subscribe_not_found(self):
        """Testa vaga inexistente (status 404)."""
        not_found_url = reverse('core:volunteer_subscribe', kwargs={'pk': 9999})
        response = self.client.post(
            not_found_url,
            data={'name': 'Lucas'},
            headers={'x-requested-with': 'XMLHttpRequest'}
        )
        self.assertEqual(response.status_code, 404)


class AjaxDashboardTests(TestCase):
    def setUp(self):
        self.client = Client()
        self.user = User.objects.create_user(
            username='admin_test',
            email='admin@ong.org',
            password='secretpassword'
        )
        self.animal = Animal.objects.create(
            name='Luna',
            species='Gato',
            age='1 ano',
            description='Dócil'
        )
        self.adoption = AdoptionRequest.objects.create(
            animal=self.animal,
            name='Pedro Alves',
            email='pedro@teste.com',
            phone='(11) 99999-1111',
            reason='Quero adotar a Luna.',
            status='Pendente'
        )
        self.opportunity = VolunteerOpportunity.objects.create(
            title='Auxiliar de Cuidados',
            schedule='Domingos',
            description='Cuidados gerais'
        )
        self.volunteer = VolunteerSubscription.objects.create(
            opportunity=self.opportunity,
            name='Clara Mendes',
            email='clara@teste.com',
            phone='(11) 98888-2222',
            message='Quero ajudar aos domingos.',
            status='Pendente'
        )

    def test_unauthenticated_ajax_status_change_denied(self):
        """Usuário não logado tentando alterar status via AJAX recebe 403 Forbidden."""
        url = reverse('core:update_adoption_status', kwargs={'pk': self.adoption.pk, 'status': 'Aprovado'})
        response = self.client.post(
            url,
            headers={'x-requested-with': 'XMLHttpRequest'}
        )
        self.assertEqual(response.status_code, 403)
        json_data = response.json()
        self.assertFalse(json_data['success'])

        # Status deve continuar inalterado
        self.adoption.refresh_from_db()
        self.assertEqual(self.adoption.status, 'Pendente')

    def test_get_method_rejected_for_status_change(self):
        """Requisição GET para alteração de status deve ser rejeitada (405 para AJAX)."""
        self.client.login(username='admin_test', password='secretpassword')
        url = reverse('core:update_adoption_status', kwargs={'pk': self.adoption.pk, 'status': 'Aprovado'})
        response = self.client.get(
            url,
            headers={'x-requested-with': 'XMLHttpRequest'}
        )
        self.assertEqual(response.status_code, 405)
        self.adoption.refresh_from_db()
        self.assertEqual(self.adoption.status, 'Pendente')

    def test_ajax_approve_adoption_success(self):
        """Aprovar solicitação de adoção via POST AJAX (status 200, status no banco vira 'Aprovado')."""
        self.client.login(username='admin_test', password='secretpassword')
        url = reverse('core:update_adoption_status', kwargs={'pk': self.adoption.pk, 'status': 'Aprovado'})
        response = self.client.post(
            url,
            headers={'x-requested-with': 'XMLHttpRequest'}
        )
        self.assertEqual(response.status_code, 200)
        json_data = response.json()
        self.assertTrue(json_data['success'])
        self.assertEqual(json_data['new_status'], 'Aprovado')

        self.adoption.refresh_from_db()
        self.assertEqual(self.adoption.status, 'Aprovado')

    def test_ajax_reject_adoption_success(self):
        """Rejeitar solicitação de adoção via POST AJAX (status 200, status vira 'Rejeitado')."""
        self.client.login(username='admin_test', password='secretpassword')
        url = reverse('core:update_adoption_status', kwargs={'pk': self.adoption.pk, 'status': 'Rejeitado'})
        response = self.client.post(
            url,
            headers={'x-requested-with': 'XMLHttpRequest'}
        )
        self.assertEqual(response.status_code, 200)
        json_data = response.json()
        self.assertTrue(json_data['success'])
        self.assertEqual(json_data['new_status'], 'Rejeitado')

        self.adoption.refresh_from_db()
        self.assertEqual(self.adoption.status, 'Rejeitado')

    def test_ajax_approve_volunteer_success(self):
        """Aprovar voluntário via POST AJAX."""
        self.client.login(username='admin_test', password='secretpassword')
        url = reverse('core:update_volunteer_status', kwargs={'pk': self.volunteer.pk, 'status': 'Aprovado'})
        response = self.client.post(
            url,
            headers={'x-requested-with': 'XMLHttpRequest'}
        )
        self.assertEqual(response.status_code, 200)
        json_data = response.json()
        self.assertTrue(json_data['success'])

        self.volunteer.refresh_from_db()
        self.assertEqual(self.volunteer.status, 'Aprovado')

    def test_ajax_invalid_status_value(self):
        """Enviar status não permitido retorna 400 Bad Request."""
        self.client.login(username='admin_test', password='secretpassword')
        url = reverse('core:update_adoption_status', kwargs={'pk': self.adoption.pk, 'status': 'QualquerCoisa'})
        response = self.client.post(
            url,
            headers={'x-requested-with': 'XMLHttpRequest'}
        )
        self.assertEqual(response.status_code, 400)
        json_data = response.json()
        self.assertFalse(json_data['success'])
