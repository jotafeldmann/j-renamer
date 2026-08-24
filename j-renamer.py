#!/usr/bin/env python3

# Importa csv para ler e escrever o arquivo j-renamer.csv.
import csv

# Importa re para usar expressões regulares na detecção do ano e limpeza do título.
import re

# Importa sys para ler os parâmetros passados na linha de comando.
import sys

# Importa datetime para descobrir o ano atual automaticamente.
from datetime import datetime

# Importa Path para trabalhar com caminhos de arquivos de forma segura e portátil.
from pathlib import Path

# Importa Counter para detectar quando dois arquivos geram o mesmo nome de destino.
from collections import Counter


# Define o nome deste programa para reutilizar nas mensagens e no help.
PROGRAM_NAME = "j-renamer"

# Define o nome do arquivo CSV que guarda o plano e o histórico das renomeações.
CSV_NAME = "j-renamer.csv"

# O script trabalha sempre na pasta em que o próprio arquivo j-renamer.py está salvo.
BASE_DIR = Path(__file__).resolve().parent

# O CSV também fica sempre ao lado do script.
CSV_PATH = BASE_DIR / CSV_NAME

# Considera 1896 como o primeiro ano válido para este caso de uso.
MIN_YEAR = 1896

# Usa o ano atual como limite máximo, para o script continuar útil nos próximos anos.
MAX_YEAR = datetime.now().year

# Define as extensões que o script considera como arquivos de vídeo ou legenda.
SUPPORTED_EXTENSIONS = {
    ".mkv",
    ".mp4",
    ".m4v",
    ".avi",
    ".mov",
    ".webm",
    ".srt",
    ".ass",
    ".ssa",
    ".sub",
    ".vtt",
}

# Define exatamente as colunas usadas pelo CSV.
CSV_FIELDS = [
    "original_name",
    "proposed_name",
    "status",
    "reason",
]

# Define quantas renomeações podem acontecer antes de salvar um checkpoint do CSV.
CHECKPOINT_EVERY = 500


# Monta o texto exibido quando o script é executado sem parâmetros ou com help.
HELP_TEXT = f"""
{PROGRAM_NAME}

Renomeia arquivos de filmes para o padrão "Título (Ano)", removendo do nome
informações técnicas desnecessárias como resolução, codec, release group etc.

O script primeiro gera um CSV para revisão. Nenhum arquivo é renomeado durante
esse passo. Depois da revisão, o comando apply usa exatamente o que está no CSV.

Autor: j

O script trabalha sempre na pasta onde j-renamer.py está localizado.
Não é necessário informar o caminho da pasta.

Uso:

  python3 j-renamer.py scan
      Analisa os arquivos da pasta onde o script está localizado.
      Cria ou atualiza j-renamer.csv.
      Adiciona somente arquivos novos.
      Nenhum arquivo é renomeado.

  python3 j-renamer.py apply
      Lê j-renamer.csv.
      Renomeia somente linhas com status=pending.
      Usa exatamente o valor da coluna proposed_name.
      Atualiza status=renamed quando termina com sucesso.

  python3 j-renamer.py
  python3 j-renamer.py help
  python3 j-renamer.py -h
  python3 j-renamer.py --help
      Mostra esta ajuda.

Fluxo recomendado:

  1. Coloque j-renamer.py dentro da pasta que contém os filmes.

  2. Execute:
       python3 j-renamer.py scan

  3. Abra j-renamer.csv e revise a coluna proposed_name.

  4. Casos que o script não consegue interpretar com segurança recebem
     status=review e uma explicação na coluna reason.

  5. Você pode corrigir esses casos manualmente ou enviar o CSV para uma IA,
     como o ChatGPT, e pedir para revisar somente as linhas status=review.

     Exemplo de pedido para a IA:
       "Revise somente as linhas com status=review. Quando conseguir identificar
       com segurança o filme, preencha proposed_name no formato Título (Ano).ext.
       Não altere original_name. Se não tiver certeza, deixe para revisão manual."

  6. Depois de revisar uma sugestão, altere seu status para pending.

  7. Execute:
       python3 j-renamer.py apply

  8. Quando novos filmes forem adicionados à pasta, execute scan novamente.
     O CSV existente é preservado e somente arquivos ainda desconhecidos são
     adicionados.

Status possíveis:

  pending
      O nome foi interpretado e está pronto para apply.

  renamed
      O arquivo já foi renomeado com sucesso.

  review
      O arquivo precisa de revisão manual ou por IA.

  skipped
      O arquivo não precisa ser alterado.

  error
      Houve um problema durante apply.

Regras principais:

  - procura um único ano entre {MIN_YEAR} e {MAX_YEAR}
  - considera o texto antes do ano como título
  - transforma pontos e underscores do título em espaços
  - remove tudo que aparece depois do ano
  - preserva a extensão original
  - arquivos sem ano não são alterados automaticamente
  - arquivos com mais de um possível ano vão para review
  - nomes existentes nunca são sobrescritos
  - scan nunca renomeia arquivos
  - apply nunca recalcula nomes; ele obedece ao CSV
""".strip()


# Cria uma expressão regular que encontra números de quatro dígitos isolados.
YEAR_PATTERN = re.compile(r"(?<!\d)(\d{4})(?!\d)")


# Esta função lê o CSV existente e devolve todas as linhas como uma lista de dicionários.
def load_csv():
    # Se o CSV ainda não existe, não há histórico para carregar.
    if not CSV_PATH.exists():
        # Retorna uma lista vazia para representar um CSV novo.
        return []

    # Abre o CSV em modo leitura usando UTF-8 com BOM para funcionar bem no Excel.
    with CSV_PATH.open("r", encoding="utf-8-sig", newline="") as file:
        # Cria um leitor que usa os nomes das colunas como chaves do dicionário.
        reader = csv.DictReader(file)

        # Valida se o arquivo possui exatamente as colunas que este script espera.
        if reader.fieldnames != CSV_FIELDS:
            # Interrompe com uma mensagem clara para evitar corromper um CSV incompatível.
            raise ValueError(
                f"{CSV_NAME} possui colunas inesperadas. Esperado: {', '.join(CSV_FIELDS)}"
            )

        # Converte todas as linhas do leitor em uma lista para poder editar em memória.
        return list(reader)


# Esta função salva todas as linhas no CSV usando escrita atômica.
def save_csv(rows):
    # Define um arquivo temporário ao lado do CSV verdadeiro.
    temp_path = CSV_PATH.with_suffix(".csv.tmp")

    # Abre o arquivo temporário para escrita usando UTF-8 com BOM.
    with temp_path.open("w", encoding="utf-8-sig", newline="") as file:
        # Cria o escritor usando a ordem fixa de colunas definida em CSV_FIELDS.
        writer = csv.DictWriter(file, fieldnames=CSV_FIELDS)

        # Escreve a linha de cabeçalho.
        writer.writeheader()

        # Escreve todas as linhas atuais.
        writer.writerows(rows)

    # Substitui o CSV antigo pelo temporário somente depois da escrita terminar com sucesso.
    temp_path.replace(CSV_PATH)


# Esta função converte separadores comuns de release em espaços sem tentar "adivinhar" o filme.
def normalize_title(raw_title):
    # Remove a sequência escapada "\." caso ela tenha vindo literalmente no nome.
    title = raw_title.replace("\\.", ".")

    # Troca pontos por espaços, como pedido para nomes no estilo release.
    title = title.replace(".", " ")

    # Troca underscores por espaços pelo mesmo motivo.
    title = title.replace("_", " ")

    # Remove espaços repetidos que podem ter surgido durante a substituição.
    title = re.sub(r"\s+", " ", title)

    # Remove espaços e separadores soltos das extremidades do título.
    title = title.strip(" ._-()[]{}")

    # Devolve o título normalizado.
    return title


# Esta função recebe um nome de arquivo e tenta criar um nome canônico "Título (Ano).ext".
def propose_name(file_name):
    # Converte o nome para Path apenas para separar stem e extensão.
    path = Path(file_name)

    # Guarda a extensão exatamente como ela aparece no arquivo original.
    suffix = path.suffix

    # Remove somente a última extensão para trabalhar com o nome principal.
    stem = path.stem

    # Procura todos os números de quatro dígitos existentes no nome.
    all_year_matches = list(YEAR_PATTERN.finditer(stem))

    # Filtra somente anos dentro da faixa definida para filmes.
    valid_matches = [
        match
        for match in all_year_matches
        if MIN_YEAR <= int(match.group(1)) <= MAX_YEAR
    ]

    # Se nenhum ano válido foi encontrado, o caso deve ser revisado manualmente ou por IA.
    if not valid_matches:
        # Retorna nome vazio, status review e a justificativa.
        return "", "review", f"Nenhum ano entre {MIN_YEAR} e {MAX_YEAR} encontrado."

    # Se mais de um ano válido aparece, o script não escolhe sozinho para evitar falsos positivos.
    if len(valid_matches) > 1:
        # Lista os anos encontrados para facilitar a revisão.
        years = ", ".join(match.group(1) for match in valid_matches)

        # Envia o caso para revisão em vez de arriscar usar o ano errado.
        return "", "review", f"Mais de um possível ano encontrado: {years}."

    # Pega a única ocorrência de ano considerada segura.
    year_match = valid_matches[0]

    # Converte o ano encontrado para inteiro para validações e formatação.
    year = int(year_match.group(1))

    # Pega somente tudo que aparece antes do ano, pois o restante é considerado metadado técnico.
    raw_title = stem[: year_match.start()]

    # Remove um parêntese ou colchete de abertura que esteja imediatamente antes do ano.
    raw_title = re.sub(r"[\s._\-([{]+$", "", raw_title)

    # Normaliza o candidato a título.
    title = normalize_title(raw_title)

    # Se o título ficou vazio, não há informação suficiente para renomear com segurança.
    if not title:
        # Envia para revisão com uma razão explícita.
        return "", "review", "O ano foi encontrado, mas o título ficou vazio."

    # Monta o nome final no formato desejado, preservando a extensão original.
    proposed = f"{title} ({year}){suffix}"

    # Se o arquivo já tem exatamente o nome final, não há nada a fazer.
    if proposed == file_name:
        # Marca como skipped para não entrar em apply.
        return proposed, "skipped", "O arquivo já está no formato desejado."

    # Para os demais casos, a sugestão está pronta para revisão/aplicação.
    return proposed, "pending", f"Ano {year} encontrado; conteúdo posterior ao ano será removido."


# Esta função retorna os arquivos elegíveis existentes diretamente na pasta do script.
def list_candidate_files():
    # Cria uma lista vazia para acumular os arquivos encontrados.
    files = []

    # Percorre somente os itens diretamente dentro de BASE_DIR, sem entrar em subpastas.
    for path in BASE_DIR.iterdir():
        # Ignora qualquer item que não seja um arquivo normal.
        if not path.is_file():
            # Passa para o próximo item da pasta.
            continue

        # Ignora arquivos ocultos, como .DS_Store.
        if path.name.startswith("."):
            # Passa para o próximo arquivo.
            continue

        # Ignora extensões que não pertencem à lista de vídeos/legendas suportados.
        if path.suffix.lower() not in SUPPORTED_EXTENSIONS:
            # Passa para o próximo arquivo.
            continue

        # Adiciona o arquivo válido à lista.
        files.append(path)

    # Ordena alfabeticamente sem diferenciar maiúsculas de minúsculas para deixar o CSV previsível.
    files.sort(key=lambda item: item.name.casefold())

    # Devolve a lista final.
    return files


# Esta função implementa o comando scan.
def command_scan():
    # Carrega o CSV existente para preservar histórico e correções manuais.
    rows = load_csv()

    # Cria um conjunto com todos os nomes originais já conhecidos pelo CSV.
    known_original_names = {
        row["original_name"]
        for row in rows
        if row.get("original_name")
    }

    # Cria também um conjunto com nomes de destino já registrados no CSV.
    known_proposed_names = {
        row["proposed_name"]
        for row in rows
        if row.get("proposed_name")
    }

    # Junta originais e destinos para evitar que um arquivo já renomeado seja adicionado como "novo".
    known_names = known_original_names | known_proposed_names

    # Lista os arquivos atualmente existentes na pasta.
    files = list_candidate_files()

    # Cria uma lista só para as novas linhas que serão adicionadas nesta execução.
    new_rows = []

    # Percorre cada arquivo encontrado.
    for path in files:
        # Se o nome já existe no histórico, não cria uma linha duplicada.
        if path.name in known_names:
            # Passa para o próximo arquivo.
            continue

        # Tenta interpretar o nome do arquivo usando as regras determinísticas.
        proposed_name, status, reason = propose_name(path.name)

        # Se existe um nome proposto, verifica se ele já existe fisicamente na pasta.
        if proposed_name:
            # Monta o caminho completo do destino proposto.
            proposed_path = BASE_DIR / proposed_name

            # Se o destino já existe e não é o próprio arquivo, o script não deve sobrescrevê-lo.
            if proposed_path.exists() and proposed_path.name != path.name:
                # Muda o status para review para exigir decisão humana.
                status = "review"

                # Explica o conflito na coluna reason.
                reason = f"O destino já existe: {proposed_name}"

        # Adiciona a linha nova sem modificar nenhuma linha antiga do CSV.
        new_rows.append(
            {
                "original_name": path.name,
                "proposed_name": proposed_name,
                "status": status,
                "reason": reason,
            }
        )

    # Conta quantas vezes cada nome proposto aparece entre linhas que poderiam ser renomeadas.
    proposed_counts = Counter(
        row["proposed_name"]
        for row in rows + new_rows
        if row.get("proposed_name") and row.get("status") in {"pending", "review"}
    )

    # Percorre somente as linhas novas para marcar destinos duplicados antes de salvar.
    for row in new_rows:
        # Pega o nome proposto da linha atual.
        proposed_name = row["proposed_name"]

        # Se esse mesmo destino aparece mais de uma vez, a decisão precisa ser revisada.
        if proposed_name and proposed_counts[proposed_name] > 1:
            # Marca o caso como review.
            row["status"] = "review"

            # Registra o motivo do problema.
            row["reason"] = f"Mais de um arquivo aponta para o mesmo destino: {proposed_name}"

    # Acrescenta as novas linhas ao histórico existente.
    rows.extend(new_rows)

    # Salva o CSV mesmo quando não existem novidades, garantindo que ele exista após o primeiro scan.
    save_csv(rows)

    # Conta quantos dos arquivos novos estão prontos para aplicação.
    pending_count = sum(1 for row in new_rows if row["status"] == "pending")

    # Conta quantos precisam de revisão.
    review_count = sum(1 for row in new_rows if row["status"] == "review")

    # Conta quantos já estavam no formato final.
    skipped_count = sum(1 for row in new_rows if row["status"] == "skipped")

    # Mostra um resumo curto da execução.
    print(f"Pasta: {BASE_DIR}")

    # Mostra onde o CSV foi salvo.
    print(f"CSV:   {CSV_PATH}")

    # Mostra a quantidade total de arquivos elegíveis encontrados fisicamente.
    print(f"Arquivos encontrados: {len(files)}")

    # Mostra quantos eram realmente novos para o CSV.
    print(f"Novos adicionados:    {len(new_rows)}")

    # Mostra quantos estão prontos para renomear.
    print(f"Pending:              {pending_count}")

    # Mostra quantos precisam ser revisados.
    print(f"Review:               {review_count}")

    # Mostra quantos não precisam de alteração.
    print(f"Skipped:              {skipped_count}")

    # Se há casos para revisão, lembra que eles podem ser enviados para uma IA.
    if review_count:
        # Exibe a orientação de revisão sem obrigar o uso de IA.
        print("\nHá casos com status=review. Revise manualmente ou envie o CSV para uma IA.")

    # Encerra lembrando que scan nunca fez renomeações.
    print("\nNenhum arquivo foi renomeado por scan.")


# Esta função verifica se proposed_name é apenas um nome de arquivo e não tenta sair da pasta.
def is_safe_file_name(file_name):
    # Um valor vazio nunca é um destino válido.
    if not file_name:
        # Retorna falso imediatamente.
        return False

    # Path(file_name).name precisa ser idêntico ao texto recebido para não haver caminho embutido.
    if Path(file_name).name != file_name:
        # Rejeita caminhos como ../arquivo.mkv ou subpasta/arquivo.mkv.
        return False

    # No macOS e Unix, barra representa separador de diretório e não pode fazer parte do destino.
    if "/" in file_name:
        # Rejeita o nome inseguro.
        return False

    # Se passou por todas as verificações, o nome é considerado seguro para esta ferramenta.
    return True


# Esta função implementa o comando apply.
def command_apply():
    # O comando apply depende do CSV criado e revisado anteriormente.
    if not CSV_PATH.exists():
        # Interrompe com uma instrução clara se o CSV não existe.
        raise FileNotFoundError(f"{CSV_NAME} não existe. Execute primeiro: python3 j-renamer.py scan")

    # Carrega todas as linhas do CSV exatamente como foram revisadas.
    rows = load_csv()

    # Conta quantas linhas estão explicitamente aprovadas com status pending.
    pending_total = sum(1 for row in rows if row.get("status") == "pending")

    # Se não há nada pendente, não existe trabalho a fazer.
    if pending_total == 0:
        # Informa o usuário e retorna sem tocar nos arquivos.
        print("Nenhuma linha com status=pending. Nada foi renomeado.")

        # Encerra a função.
        return

    # Mostra quantas renomeações o script tentará executar.
    print(f"Linhas pending: {pending_total}")

    # Reforça que o CSV é a fonte de verdade durante apply.
    print("apply usará exatamente os valores de proposed_name do CSV.\n")

    # Inicializa o contador de sucessos.
    renamed_count = 0

    # Inicializa o contador de erros.
    error_count = 0

    # Inicializa um contador para checkpoints periódicos.
    changes_since_checkpoint = 0

    # Usa try para garantir que Ctrl+C também salve os status já atualizados em memória.
    try:
        # Percorre todas as linhas do CSV na ordem em que aparecem.
        for row in rows:
            # Ignora qualquer linha que não esteja explicitamente marcada como pending.
            if row.get("status") != "pending":
                # Passa para a próxima linha.
                continue

            # Lê o nome original exatamente como está registrado no CSV.
            original_name = row.get("original_name", "")

            # Lê o nome proposto exatamente como foi revisado no CSV.
            proposed_name = row.get("proposed_name", "")

            # Verifica se o nome de destino é seguro e não contém caminhos.
            if not is_safe_file_name(proposed_name):
                # Marca a linha como erro para impedir qualquer alteração arriscada.
                row["status"] = "error"

                # Explica o motivo.
                row["reason"] = "proposed_name vazio ou contém um caminho inválido."

                # Incrementa o contador de erros.
                error_count += 1

                # Passa para a próxima linha.
                continue

            # Monta o caminho completo do arquivo original dentro da pasta do script.
            source = BASE_DIR / original_name

            # Monta o caminho completo do destino dentro da mesma pasta.
            target = BASE_DIR / proposed_name

            # Se origem e destino são iguais, não faz sentido executar rename.
            if source == target:
                # Marca como skipped.
                row["status"] = "skipped"

                # Explica que o nome já estava correto.
                row["reason"] = "original_name e proposed_name são iguais."

                # Passa para a próxima linha.
                continue

            # Se a origem não existe, verifica se isso pode ser uma renomeação já concluída antes de um crash.
            if not source.exists():
                # Se o destino existe, assume uma reconciliação conservadora do histórico.
                if target.exists():
                    # Marca como renamed porque o estado em disco corresponde ao destino planejado.
                    row["status"] = "renamed"

                    # Registra que o status foi reconciliado em vez de renomeado agora.
                    row["reason"] = "Origem ausente e destino existente; status reconciliado como renamed."

                    # Incrementa o contador de sucessos reconciliados.
                    renamed_count += 1

                    # Passa para a próxima linha.
                    continue

                # Se nem origem nem destino existem, a linha precisa de investigação.
                row["status"] = "error"

                # Registra o motivo do erro.
                row["reason"] = "Arquivo original não encontrado."

                # Incrementa o contador de erros.
                error_count += 1

                # Passa para a próxima linha.
                continue

            # Se o destino já existe, nunca sobrescreve.
            if target.exists():
                # Marca a linha como erro.
                row["status"] = "error"

                # Explica exatamente qual destino causou o conflito.
                row["reason"] = f"Destino já existe; nada foi sobrescrito: {proposed_name}"

                # Incrementa o contador de erros.
                error_count += 1

                # Passa para a próxima linha.
                continue

            # Tenta executar a renomeação real no sistema de arquivos.
            try:
                # Renomeia o arquivo dentro da mesma pasta.
                source.rename(target)

                # Marca a linha como concluída.
                row["status"] = "renamed"

                # Atualiza a explicação para registrar o sucesso.
                row["reason"] = "Renomeado com sucesso."

                # Incrementa o contador de sucessos.
                renamed_count += 1

                # Incrementa o contador usado para salvar checkpoints.
                changes_since_checkpoint += 1

                # Mostra a operação realizada para acompanhamento no Terminal.
                print(f"OK: {original_name} -> {proposed_name}")

            # Captura erros do sistema de arquivos sem interromper todo o lote.
            except OSError as exc:
                # Marca somente esta linha como erro.
                row["status"] = "error"

                # Guarda a mensagem original do sistema operacional para facilitar diagnóstico.
                row["reason"] = f"Erro ao renomear: {exc}"

                # Incrementa o contador de erros.
                error_count += 1

                # Mostra o erro no Terminal.
                print(f"ERRO: {original_name}: {exc}")

            # Quando muitas alterações se acumularam, salva um checkpoint do CSV.
            if changes_since_checkpoint >= CHECKPOINT_EVERY:
                # Persiste os status atuais em disco usando escrita atômica.
                save_csv(rows)

                # Zera o contador até o próximo checkpoint.
                changes_since_checkpoint = 0

        # Ao terminar o loop normalmente, salva o estado final de todas as linhas.
        save_csv(rows)

    # Captura Ctrl+C para não perder o estado que já foi atualizado em memória.
    except KeyboardInterrupt:
        # Salva imediatamente o CSV antes de encerrar.
        save_csv(rows)

        # Informa que o processamento foi interrompido pelo usuário.
        print("\nInterrompido pelo usuário. O CSV foi salvo com o progresso atual.")

        # Encerra com código diferente de zero para indicar interrupção.
        raise SystemExit(130)

    # Mostra uma linha em branco antes do resumo final.
    print()

    # Mostra quantos arquivos foram renomeados ou reconciliados como concluídos.
    print(f"Renamed: {renamed_count}")

    # Mostra quantos casos terminaram com erro.
    print(f"Errors:  {error_count}")

    # Mostra novamente onde o histórico atualizado foi salvo.
    print(f"CSV:     {CSV_PATH}")


# Esta função é o ponto de entrada do programa.
def main():
    # Se nenhum argumento foi fornecido, mostra o help em vez de assumir uma ação perigosa.
    if len(sys.argv) == 1:
        # Imprime o texto completo de ajuda.
        print(HELP_TEXT)

        # Encerra normalmente.
        return

    # Lê somente o primeiro argumento e normaliza para minúsculas.
    command = sys.argv[1].lower()

    # Se o argumento pede ajuda, mostra exatamente o mesmo help do modo sem parâmetros.
    if command in {"help", "-h", "--help"}:
        # Imprime o help.
        print(HELP_TEXT)

        # Encerra normalmente.
        return

    # Se o comando é scan, executa somente a análise e geração/atualização do CSV.
    if command == "scan":
        # Chama a implementação do scan.
        command_scan()

        # Encerra para não cair nas demais condições.
        return

    # Se o comando é apply, executa as renomeações aprovadas no CSV.
    if command == "apply":
        # Chama a implementação do apply.
        command_apply()

        # Encerra para não cair no tratamento de comando inválido.
        return

    # Qualquer outro argumento é considerado inválido.
    print(f"Comando desconhecido: {sys.argv[1]}\n")

    # Depois do erro, mostra o help para explicar os comandos disponíveis.
    print(HELP_TEXT)

    # Encerra com código 2, convencional para erro de uso na linha de comando.
    raise SystemExit(2)


# Esta condição garante que main só seja executada quando o arquivo é chamado diretamente.
if __name__ == "__main__":
    # Executa o programa e trata erros previsíveis com mensagens amigáveis.
    try:
        # Chama a função principal.
        main()

    # Captura erros de arquivo ausente, como tentar apply antes do scan.
    except FileNotFoundError as exc:
        # Mostra somente a mensagem útil, sem traceback desnecessário para o usuário final.
        print(f"Erro: {exc}")

        # Encerra com erro.
        raise SystemExit(1)

    # Captura CSV incompatível ou outro problema de validação explícita.
    except ValueError as exc:
        # Mostra a mensagem amigável.
        print(f"Erro: {exc}")

        # Encerra com erro.
        raise SystemExit(1)
