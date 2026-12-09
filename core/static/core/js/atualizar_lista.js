document.querySelectorAll('[data-atualizar]').forEach(lista => {
    const url = new URL(window.location.href);
    url.searchParams.set('atualizar', '1');

    async function atualizar() {
        try {
            if (document.hidden) return;
            const resposta = await fetch(url, { cache: 'no-store' });
            if (!resposta.ok || resposta.redirected) return;
            const pagina = new DOMParser().parseFromString(await resposta.text(), 'text/html');
            const atualizada = pagina.getElementById(lista.id);
            if (atualizada) {
                lista.dispatchEvent(new CustomEvent('lista:atualizar', { detail: atualizada }));
            }
        } catch {
            // Tenta novamente no próximo intervalo.
        } finally {
            window.setTimeout(atualizar, Number(lista.dataset.atualizar));
        }
    }

    window.setTimeout(atualizar, Number(lista.dataset.atualizar));
});
