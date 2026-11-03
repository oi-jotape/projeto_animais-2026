/**
 * ajax.js - Gerenciamento de Requisições Assíncronas (AJAX) com Fetch API
 * Projeto: Ajuda Animais (Django)
 *
 * Este script implementa comunicação assíncrona com o backend Django utilizando:
 * - JavaScript Vanilla (sem jQuery ou Axios)
 * - Fetch API para requisições HTTP assíncronas
 * - Tratamento seguro de token CSRF
 * - Manipulação do DOM para atualização visual sem recarregar a página
 */

/**
 * Função utilitária para obter o token CSRF a partir dos cookies do navegador.
 * Padrão recomendado pela documentação oficial do Django.
 * 
 * @param {string} name - Nome do cookie (ex: 'csrftoken')
 * @returns {string|null} - Valor do cookie ou null se não encontrado
 */
function getCookie(name) {
    let cookieValue = null;
    if (document.cookie && document.cookie !== '') {
        const cookies = document.cookie.split(';');
        for (let i = 0; i < cookies.length; i++) {
            const cookie = cookies[i].trim();
            if (cookie.substring(0, name.length + 1) === (name + '=')) {
                cookieValue = decodeURIComponent(cookie.substring(name.length + 1));
                break;
            }
        }
    }
    return cookieValue;
}

/**
 * Obtém o token CSRF ativo na página.
 * Primeiro tenta capturar do campo oculto do formulário {% csrf_token %}.
 * Se não encontrar, tenta ler o cookie 'csrftoken'.
 * 
 * @returns {string} - Token CSRF
 */
function getCsrfToken() {
    const inputToken = document.querySelector('[name=csrfmiddlewaretoken]');
    if (inputToken && inputToken.value) {
        return inputToken.value;
    }
    return getCookie('csrftoken') || '';
}

/**
 * Exibe um alerta estilizado com Bootstrap em um contêiner específico.
 * 
 * @param {HTMLElement} container - Elemento onde o alerta será inserido
 * @param {string} type - Tipo do alerta ('success', 'danger', 'warning', 'info')
 * @param {string} message - Mensagem a ser exibida
 */
function showBootstrapAlert(container, type, message) {
    if (!container) return;

    let iconClass = 'bi-info-circle-fill';
    if (type === 'success') iconClass = 'bi-check-circle-fill';
    if (type === 'danger') iconClass = 'bi-exclamation-triangle-fill';
    if (type === 'warning') iconClass = 'bi-exclamation-circle-fill';

    container.innerHTML = `
        <div class="alert alert-${type} alert-dismissible fade show d-flex align-items-center" role="alert">
            <i class="bi ${iconClass} me-2 fs-5 flex-shrink-0"></i>
            <div>${message}</div>
            <button type="button" class="btn-close" data-bs-dismiss="alert" aria-label="Fechar"></button>
        </div>
    `;

    // Garante que o usuário veja a mensagem rolando a tela até o contêiner se necessário
    container.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
}

/**
 * Remove mensagens de erro e classes de validação anteriores de um formulário.
 * 
 * @param {HTMLFormElement} form - O formulário a ser limpo
 */
function clearValidationErrors(form) {
    // Remove classe is-invalid de todos os inputs e textareas
    form.querySelectorAll('.is-invalid').forEach(input => {
        input.classList.remove('is-invalid');
    });

    // Remove elementos de feedback de erro anteriores
    form.querySelectorAll('.ajax-error-feedback').forEach(feedback => {
        feedback.remove();
    });
}

/**
 * Exibe erros de validação retornados pelo Django Form diretamente abaixo de cada campo.
 * 
 * @param {HTMLFormElement} form - O formulário onde os erros serão destacados
 * @param {Object} errors - Dicionário de erros { "nome_do_campo": ["Erro 1", "Erro 2"] }
 */
function renderValidationErrors(form, errors) {
    for (const [fieldName, errorMessages] of Object.entries(errors)) {
        const input = form.querySelector(`[name="${fieldName}"]`);
        if (input) {
            input.classList.add('is-invalid');

            // Cria mensagem de erro abaixo do campo
            const feedbackDiv = document.createElement('div');
            feedbackDiv.className = 'invalid-feedback ajax-error-feedback d-block';
            feedbackDiv.innerHTML = errorMessages.join('<br>');

            // Insere logo após o input correspondente
            input.insertAdjacentElement('afterend', feedbackDiv);
        }
    }
}

/**
 * Configura o envio assíncrono (AJAX) de um formulário via Fetch API.
 * 
 * @param {string} formId - ID do formulário HTML
 * @param {string} alertContainerId - ID do elemento onde as mensagens serão exibidas
 * @param {string} loadingMessage - Mensagem exibida no botão durante o envio
 */
function initAjaxForm(formId, alertContainerId, loadingMessage = 'Enviando...') {
    const form = document.getElementById(formId);
    const alertContainer = document.getElementById(alertContainerId);

    if (!form) return;

    form.addEventListener('submit', function (event) {
        // 1. Evita o envio tradicional que recarregaria a página
        event.preventDefault();

        // 2. Localiza o botão de envio do formulário
        const submitBtn = form.querySelector('button[type="submit"]');
        const originalBtnHtml = submitBtn ? submitBtn.innerHTML : '';

        // 3. Limpa alertas e erros anteriores
        if (alertContainer) alertContainer.innerHTML = '';
        clearValidationErrors(form);

        // 4. Desabilita o botão e mostra indicador de carregamento
        if (submitBtn) {
            submitBtn.disabled = true;
            submitBtn.innerHTML = `
                <span class="spinner-border spinner-border-sm me-2" role="status" aria-hidden="true"></span>
                ${loadingMessage}
            `;
        }

        // 5. Captura os dados do formulário com FormData
        const formData = new FormData(form);
        const actionUrl = form.getAttribute('action') || window.location.href;

        // 6. Envia a requisição assíncrona ao Django via fetch()
        fetch(actionUrl, {
            method: 'POST',
            headers: {
                'X-Requested-With': 'XMLHttpRequest', // Identifica para o Django como requisição AJAX
                'Accept': 'application/json',
                'X-CSRFToken': getCsrfToken()        // Proteção CSRF obrigatória do Django
            },
            body: formData
        })
        .then(response => {
            // Converte a resposta do servidor para JSON
            return response.json().then(data => ({
                status: response.status,
                ok: response.ok,
                data: data
            }));
        })
        .then(({ status, ok, data }) => {
            if (ok) {
                // Sucesso (HTTP 200/201)
                showBootstrapAlert(alertContainer, 'success', data.message || 'Solicitação enviada com sucesso!');
                form.reset(); // Limpa os campos preenchidos
            } else if (status === 400) {
                // Erro de validação nos campos (HTTP 400)
                const errorMsg = data.message || 'Não foi possível enviar sua solicitação. Verifique os campos.';
                showBootstrapAlert(alertContainer, 'danger', errorMsg);
                if (data.errors) {
                    renderValidationErrors(form, data.errors);
                }
            } else if (status === 403) {
                // Erro de autorização / CSRF (HTTP 403)
                showBootstrapAlert(alertContainer, 'danger', data.message || 'Acesso negado ou token de segurança inválido.');
            } else {
                // Outro erro retornado pelo servidor
                showBootstrapAlert(alertContainer, 'danger', data.message || `Erro no servidor (Código: ${status}).`);
            }
        })
        .catch(error => {
            // Erro de rede ou comunicação com o servidor
            console.error('Erro na requisição AJAX:', error);
            showBootstrapAlert(
                alertContainer,
                'danger',
                'Não foi possível se comunicar com o servidor. Verifique sua conexão e tente novamente.'
            );
        })
        .finally(() => {
            // Reabilita o botão de envio e restaura o conteúdo original
            if (submitBtn) {
                submitBtn.disabled = false;
                submitBtn.innerHTML = originalBtnHtml;
            }
        });
    });
}

/**
 * Configura as ações de aprovação e rejeição de solicitações no Painel da ONG via AJAX.
 * Atualiza o status visual do pedido e remove os botões de ação sem recarregar a tela.
 */
function initDashboardStatusAjax() {
    const alertContainer = document.getElementById('dashboard-alert-container');

    // Escuta cliques nos botões de atualização de status
    document.addEventListener('click', function (event) {
        const button = event.target.closest('.btn-update-status');
        if (!button) return;

        event.preventDefault();

        const url = button.dataset.url;
        const targetStatus = button.dataset.status;
        const row = button.closest('.list-group-item');
        const actionsContainer = row ? row.querySelector('.action-buttons') : null;
        const allRowButtons = actionsContainer ? actionsContainer.querySelectorAll('button') : [button];

        if (!url) {
            console.error('URL de ação não informada no botão.');
            return;
        }

        // Salva estado original do botão clicado
        const originalBtnHtml = button.innerHTML;

        // Desabilita todos os botões daquela solicitação para evitar cliques duplicados
        allRowButtons.forEach(btn => {
            btn.disabled = true;
        });

        // Mostra spinner no botão clicado
        button.innerHTML = `
            <span class="spinner-border spinner-border-sm me-1" role="status" aria-hidden="true"></span>
            Processando...
        `;

        // Envia requisição POST assíncrona ao Django
        fetch(url, {
            method: 'POST',
            headers: {
                'X-Requested-With': 'XMLHttpRequest',
                'Accept': 'application/json',
                'X-CSRFToken': getCsrfToken()
            }
        })
        .then(response => {
            return response.json().then(data => ({
                status: response.status,
                ok: response.ok,
                data: data
            }));
        })
        .then(({ status, ok, data }) => {
            if (ok) {
                // Sucesso: atualiza visualmente o badge de status
                if (row) {
                    const badge = row.querySelector('.status-badge');
                    if (badge) {
                        badge.textContent = data.new_status || targetStatus;
                        // Atualiza a cor do Badge conforme o novo status
                        badge.className = 'badge status-badge';
                        if (targetStatus === 'Aprovado') {
                            badge.classList.add('bg-success', 'text-white');
                        } else if (targetStatus === 'Rejeitado') {
                            badge.classList.add('bg-danger', 'text-white');
                        } else {
                            badge.classList.add('bg-warning', 'text-dark');
                        }
                    }

                    // Remove os botões de ação com um efeito visual suave
                    if (actionsContainer) {
                        actionsContainer.style.transition = 'opacity 0.3s ease';
                        actionsContainer.style.opacity = '0';
                        setTimeout(() => actionsContainer.remove(), 300);
                    }
                }

                // Exibe alerta de sucesso no topo do painel
                if (alertContainer) {
                    showBootstrapAlert(
                        alertContainer,
                        'success',
                        data.message || `Status atualizado com sucesso para ${targetStatus}.`
                    );
                }
            } else {
                // Erro retornado pelo servidor
                const errorMsg = data.message || `Erro ao atualizar status (Código: ${status}).`;
                if (alertContainer) {
                    showBootstrapAlert(alertContainer, 'danger', errorMsg);
                }
                // Reabilita os botões em caso de erro
                allRowButtons.forEach(btn => {
                    btn.disabled = false;
                });
                button.innerHTML = originalBtnHtml;
            }
        })
        .catch(error => {
            console.error('Erro ao atualizar status via AJAX:', error);
            if (alertContainer) {
                showBootstrapAlert(
                    alertContainer,
                    'danger',
                    'Erro de comunicação com o servidor ao atualizar o status.'
                );
            }
            // Reabilita os botões em caso de falha de conexão
            allRowButtons.forEach(btn => {
                btn.disabled = false;
            });
            button.innerHTML = originalBtnHtml;
        });
    });
}

// Inicializa automaticamente os componentes AJAX quando o DOM estiver pronto
document.addEventListener('DOMContentLoaded', function () {
    // Formulário de Adoção
    if (document.getElementById('adoption-form')) {
        initAjaxForm('adoption-form', 'adoption-alert-container', 'Enviando solicitação...');
    }

    // Formulário de Voluntariado
    if (document.getElementById('volunteer-form')) {
        initAjaxForm('volunteer-form', 'volunteer-alert-container', 'Enviando inscrição...');
    }

    // Painel da ONG (Aprovação / Rejeição)
    if (document.querySelector('.btn-update-status')) {
        initDashboardStatusAjax();
    }
});
