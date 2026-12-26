"""Pilates: só a aula — sem LLM, sem rede, sem exercício e sem registro.

Não há fixture de `sem_rede` aqui de propósito: se um dia alguém puser chamada de modelo
nesta folha, estes testes falham por tentar sair para a internet — que é o aviso desejado.
"""

from planner.topicos import pilates


def test_a_folha_so_diz_que_tem_aula():
    assert pilates.blocos() == {"blocos": [], "abre": {"titulo": "Aula de Pilates", "capa": "Aula de Pilates"}}
