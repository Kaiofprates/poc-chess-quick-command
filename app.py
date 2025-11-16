import streamlit as st
import chess
import chess.svg
import json
import requests
import time

AI_REALM = "stackspot-freemium"
AI_CLIENT_ID = ""
AI_CLIENT_KEY = ""
AI_USER_AGENT = "ChessTutor/1.0 (Streamlit; Python requests)"

def get_jwt() -> str | None:
    try:
        url = f"https://idm.stackspot.com/{AI_REALM}/oidc/oauth/token"
        headers = {"Content-Type": "application/x-www-form-urlencoded", "User-Agent": AI_USER_AGENT}
        data = f"client_id={AI_CLIENT_ID}&grant_type=client_credentials&client_secret={AI_CLIENT_KEY}"
        r = requests.post(url, headers=headers, data=data, timeout=30)
        if r.status_code != 200:
            return None
        return r.json().get("access_token")
    except Exception:
        return None

def create_execution(jwt: str, input_data: str) -> str | None:
    try:
        url = "https://genai-code-buddy-api.stackspot.com/v1/quick-commands/create-execution/siciliana-analizer"
        headers = {"Authorization": f"Bearer {jwt}", "Content-Type": "application/json", "User-Agent": AI_USER_AGENT}
        payload = json.dumps({"input_data": input_data})
        r = requests.post(url, headers=headers, data=payload, timeout=60)
        if r.status_code != 200:
            return None
        txt = r.text.strip()
        if txt.startswith('"') and txt.endswith('"'):
            txt = txt[1:-1]
        return txt or None
    except Exception:
        return None

def poll_execution(jwt: str, execution_id: str, max_tries: int = 12, interval: float = 1.0) -> dict | None:
    try:
        url = f"https://genai-code-buddy-api.stackspot.com/v1/quick-commands/callback/{execution_id}"
        headers = {"Authorization": f"Bearer {jwt}", "Accept": "application/json", "User-Agent": AI_USER_AGENT}
        for _ in range(max_tries):
            r = requests.get(url, headers=headers, timeout=60)
            if r.status_code != 200:
                time.sleep(interval)
                continue
            try:
                obj = r.json()
            except Exception:
                time.sleep(interval)
                continue
            status = (obj.get("progress") or {}).get("status") if isinstance(obj, dict) else None
            if status == "COMPLETED":
                return obj
            time.sleep(interval)
        return None
    except Exception:
        return None

PIECE_UNICODE = {
    (chess.WHITE, chess.PAWN): "♙",
    (chess.WHITE, chess.KNIGHT): "♘",
    (chess.WHITE, chess.BISHOP): "♗",
    (chess.WHITE, chess.ROOK): "♖",
    (chess.WHITE, chess.QUEEN): "♕",
    (chess.WHITE, chess.KING): "♔",
    (chess.BLACK, chess.PAWN): "♟",
    (chess.BLACK, chess.KNIGHT): "♞",
    (chess.BLACK, chess.BISHOP): "♝",
    (chess.BLACK, chess.ROOK): "♜",
    (chess.BLACK, chess.QUEEN): "♛",
    (chess.BLACK, chess.KING): "♚",
}

def piece_to_unicode(piece: chess.Piece | None) -> str:
    if piece is None:
        return ""
    return PIECE_UNICODE.get((piece.color, piece.piece_type), "")

def render_board(board, orientation):
    """Gera o SVG do tabuleiro de xadrez."""
    return chess.svg.board(board=board, size=600, orientation=orientation)

def get_capture_history(board: chess.Board):
    """Reconstrói o histórico de capturas em ordem cronológica.
    Retorna uma lista de dicionários: {ply, san, captured_unicode, captured_color}
    """
    temp = chess.Board()
    history = []
    for ply, move in enumerate(board.move_stack, start=1):
        is_cap = temp.is_capture(move)
        # Captura a peça antes de executar o lance
        captured_piece = None
        if is_cap:
            if temp.is_en_passant(move):
                # Casa da peça capturada no en passant
                file_idx = chess.square_file(move.to_square)
                rank_idx = chess.square_rank(move.to_square)
                captured_rank = rank_idx - 1 if temp.turn == chess.WHITE else rank_idx + 1
                captured_sq = chess.square(file_idx, captured_rank)
                captured_piece = temp.piece_at(captured_sq)
            else:
                captured_piece = temp.piece_at(move.to_square)
        san = temp.san(move)
        temp.push(move)
        if is_cap:
            history.append({
                "ply": ply,
                "san": san,
                "captured_unicode": piece_to_unicode(captured_piece),
                "captured_color": "brancas" if (captured_piece and captured_piece.color == chess.WHITE) else "pretas",
            })
    return history

def is_sicilian_candidate(board: chess.Board, move: chess.Move) -> bool:
    """Heurística simples para destacar lances que podem levar à Siciliana.
    - No lance inicial das brancas: 1. e2e4
    - Na resposta inicial das pretas: 1... c7c5 quando o último lance foi e2e4
    - Em transposições iniciais: se as brancas já jogaram e4 em algum momento e c7c5 é legal agora
    """
    try:
        # Cópia para análise sem alterar o tabuleiro real
        b = board
        uci = move.uci()
        # Caso 1: primeiro lance das brancas recomendando 1.e4
        if b.turn == chess.WHITE and b.fullmove_number == 1 and uci == "e2e4":
            return True
        # Caso 2: pretas respondendo 1...c5 após 1.e4
        if b.turn == chess.BLACK and b.fullmove_number == 1:
            if len(b.move_stack) >= 1:
                last = b.move_stack[-1].uci()
                if last == "e2e4" and uci == "c7c5":
                    return True
        # Caso 3: se e4 já foi jogado e c5 é possível agora para as pretas
        if b.turn == chess.BLACK and uci == "c7c5":
            for mv in b.move_stack:
                if mv.uci() == "e2e4":
                    return True
        return False
    except Exception:
        return False

def main():
    st.set_page_config(page_title="Treinador de Defesa Siciliana", page_icon="♟️", layout="wide")
    st.title("Treinador de Defesa Siciliana")
    st.caption("Pratique padrões da Siciliana, veja lances candidatos e peça análises contextuais.")
    
    # Inicializa o estado do jogo
    if 'board' not in st.session_state:
        st.session_state.board = chess.Board()
    if 'orientation' not in st.session_state:
        st.session_state.orientation = chess.WHITE
    
    # Exibe o tabuleiro
    board_svg = render_board(st.session_state.board, st.session_state.orientation)
    st.components.v1.html(board_svg, height=620)
    st.caption("Seu turno!" if not st.session_state.board.is_game_over() else "Fim de jogo!")
    
    # Mostra o status do jogo
    if st.session_state.board.is_checkmate():
        st.error("Xeque-mate! " + ("Brancas" if st.session_state.board.turn == chess.BLACK else "Pretas") + " vencem!")
    elif st.session_state.board.is_stalemate():
        st.warning("Empate por afogamento!")
    elif st.session_state.board.is_insufficient_material():
        st.warning("Empate por material insuficiente!")
    elif st.session_state.board.is_check():
        st.warning("Xeque!")
    
    # Botões de controle
    reset_game = st.button("Reiniciar jogo")
    flip_board = st.button("Virar tabuleiro")
    undo_move = st.button("Desfazer lance")
    
    # Reinicia o jogo
    if reset_game:
        st.session_state.board.reset()
        st.rerun()
    
    # Inverte a orientação do tabuleiro
    if flip_board:
        st.session_state.orientation = chess.BLACK if st.session_state.orientation == chess.WHITE else chess.WHITE
        st.rerun()
    
    # Desfaz o último lance
    if undo_move:
        if len(st.session_state.board.move_stack) > 0:
            st.session_state.board.pop()
        # Evita disparar análise ao desfazer (sincroniza o ply analisado)
        st.session_state.last_analyzed_ply = len(st.session_state.board.move_stack)
        # Opcional: limpar última resposta se preferir
        # st.session_state.pop('ai_last_answer', None)
        st.rerun()
    
    # Banner contextual de orientação para a Siciliana
    if st.session_state.board.fullmove_number == 1 and len(st.session_state.board.move_stack) == 0:
        st.info("Dica: Para treinar a Siciliana, comece com 1. e4 pelas Brancas.")
    elif st.session_state.board.fullmove_number == 1 and st.session_state.board.turn == chess.BLACK:
        try:
            last = st.session_state.board.move_stack[-1].uci() if st.session_state.board.move_stack else ""
            if last == "e2e4":
                st.info("Dica: Responda com 1... c5 para entrar na Defesa Siciliana.")
        except Exception:
            pass

    # Mostra os movimentos legais disponíveis como botões clicáveis
    st.subheader("Lances disponíveis")
    st.caption("Lances marcados com • Siciliana podem transpor para a Defesa Siciliana.")
    legal_moves = list(st.session_state.board.legal_moves)
    legal_moves_uci = [m.uci() for m in legal_moves]

    # Botão de copiar a lista de lances possíveis
    l_left, l_right = st.columns([1, 0.15])
    with l_left:
        st.write("")
    with l_right:
        st.components.v1.html(
            f"""
            <div style='display:flex;justify-content:flex-end;align-items:center;margin:0;padding:0;'>
              <button id=\"copyLegalBtn\"
                style='padding:4px 10px; cursor:pointer; font-size:12px; color:#ffffff; background:#1f2937; border:1px solid #374151; border-radius:6px; box-shadow:none; outline:none; -webkit-appearance:none; appearance:none;'>
                Copiar lances
              </button>
            </div>
            <script>
              (function(){{
                var text = {json.dumps("\n".join(legal_moves_uci))};
                var btn = document.getElementById('copyLegalBtn');
                if (!btn) return;
                function notify(temp){{ var old = btn.innerText; btn.innerText = temp; setTimeout(function(){{ btn.innerText = old; }}, 1500); }}
                function fallbackCopy(){{
                  try {{
                    var ta = document.createElement('textarea'); ta.value = text; ta.style.position = 'fixed'; ta.style.top = '-1000px'; ta.style.opacity = '0';
                    document.body.appendChild(ta); ta.focus(); ta.select(); var ok = document.execCommand('copy'); document.body.removeChild(ta);
                    if (ok) notify('Copiado!'); else notify('Falhou :(');
                  }} catch(e) {{ notify('Falhou :('); }}
                }}
                btn.addEventListener('click', function(){{
                  if (navigator.clipboard && navigator.clipboard.writeText) {{
                    navigator.clipboard.writeText(text).then(function(){{ notify('Copiado!'); }}).catch(function(){{ fallbackCopy(); }});
                  }} else {{ fallbackCopy(); }}
                }});
              }})();
            </script>
            """,
            height=48,
        )
    if legal_moves:
        cols = st.columns(6)
        for idx, move in enumerate(legal_moves):
            uci = move.uci()
            label = uci
            if is_sicilian_candidate(st.session_state.board, move):
                label = f"{uci} • Siciliana"
            with cols[idx % 6]:
                if st.button(label, key=f"mv_{uci}"):
                    st.session_state.board.push(move)
                    st.rerun()
    else:
        st.write("Nenhum movimento legal disponível.")
    
    # Mostra o histórico de movimentos (formato UCI simples)
    move_history = []
    for i in range(0, len(st.session_state.board.move_stack), 2):
        move1 = st.session_state.board.move_stack[i].uci()
        move2 = st.session_state.board.move_stack[i+1].uci() if i+1 < len(st.session_state.board.move_stack) else ""
        move_history.append(f"{i//2 + 1}. {move1} {move2}")
    move_text = "\n".join(move_history) if move_history else "Nenhum movimento realizado ainda."

    # Dispara análise automática após cada novo lance
    if 'last_analyzed_ply' not in st.session_state:
        st.session_state.last_analyzed_ply = 0
    current_ply = len(st.session_state.board.move_stack)
    if current_ply != st.session_state.last_analyzed_ply and current_ply > 0:
        token = get_jwt()
        if token:
            exec_id = create_execution(token, move_text.replace("\n", " "))
            if exec_id:
                data = poll_execution(token, exec_id, max_tries=12, interval=1.0)
                if data:
                    answer = None
                    steps = data.get('steps') if isinstance(data, dict) else None
                    if isinstance(steps, list) and steps:
                        step_result = steps[0].get('step_result') if isinstance(steps[0], dict) else None
                        if isinstance(step_result, dict):
                            answer = step_result.get('answer')
                    if not answer and isinstance(data, dict):
                        answer = data.get('result')
                    if answer:
                        st.session_state['ai_last_answer'] = str(answer)
        st.session_state.last_analyzed_ply = current_ply


    left, right = st.columns([1, 0.15])
    with left:
        st.subheader("Histórico de movimentos")
    with right:
        st.components.v1.html(
            f"""
            <div style='display:flex;justify-content:flex-end;align-items:center;margin:0;padding:0;'>
              <button id="copyBtn"
                style='
                  padding:4px 10px;
                  cursor:pointer;
                  font-size:12px;
                  color:#ffffff;
                  background:#1f2937;
                  border:1px solid #374151;
                  border-radius:6px;
                  box-shadow:none; outline:none;
                  -webkit-appearance:none; appearance:none;'
              >Copiar</button>
            </div>
            <script>
              (function(){{
                var text = {json.dumps(move_text)};
                var btn = document.getElementById('copyBtn');
                if (!btn) return;
                function notify(temp){{
                  var old = btn.innerText; btn.innerText = temp; setTimeout(function(){{ btn.innerText = old; }}, 1500);
                }}
                function fallbackCopy(){{
                  try {{
                    var ta = document.createElement('textarea');
                    ta.value = text;
                    ta.style.position = 'fixed';
                    ta.style.top = '-1000px';
                    ta.style.opacity = '0';
                    document.body.appendChild(ta);
                    ta.focus();
                    ta.select();
                    var ok = document.execCommand('copy');
                    document.body.removeChild(ta);
                    if (ok) notify('Copiado!'); else notify('Falhou :(');
                  }} catch(e) {{
                    notify('Falhou :(');
                  }}
                }}
                btn.addEventListener('click', function(){{
                  if (navigator.clipboard && navigator.clipboard.writeText) {{
                    navigator.clipboard.writeText(text).then(function(){{
                      notify('Copiado!');
                    }}).catch(function(){{
                      fallbackCopy();
                    }});
                  }} else {{
                    fallbackCopy();
                  }}
                }});
              }})();
            </script>
            """,
            height=48,
        )

    st.text(move_text)

    # Consulta livre à IA
    st.markdown("---")
    st.subheader("Consulta livre à IA")
    user_free_text = st.text_area(
        "Texto para análise",
        value="",
        placeholder="Descreva uma posição, cole uma sequência de lances (ex.: 1. e2e4 c7c5 2. Cf3 d6 ...), ou faça uma pergunta.",
    )
    if st.button("Analisar IA", disabled=not bool(user_free_text.strip())):
        token = get_jwt()
        if token:
            exec_id = create_execution(token, user_free_text.strip())
            if exec_id:
                data = poll_execution(token, exec_id, max_tries=12, interval=1.0)
                if data:
                    answer = None
                    steps = data.get('steps') if isinstance(data, dict) else None
                    if isinstance(steps, list) and steps:
                        step_result = steps[0].get('step_result') if isinstance(steps[0], dict) else None
                        if isinstance(step_result, dict):
                            answer = step_result.get('answer')
                    if not answer and isinstance(data, dict):
                        answer = data.get('result')
                    if answer:
                        st.session_state['ai_last_answer'] = str(answer)

    # Mostra a análise da IA quando disponível
    if st.session_state.get('ai_last_answer'):
        st.markdown("---")
        st.subheader("Análise da IA")
        st.write(st.session_state['ai_last_answer'])

    # Mostra o histórico de capturas
    st.subheader("Histórico de capturas")
    caps = get_capture_history(st.session_state.board)
    if caps:
        lines = [f"{c['ply']}. {c['san']} — capturou {c['captured_unicode']} ({c['captured_color']})" for c in caps]
        st.text("\n".join(lines))
    else:
        st.write("Nenhuma captura até agora.")

    # Sidebar: objetivos, dicas e atalhos
    with st.sidebar:
        st.header("Sobre o treino")
        st.write("Este aplicativo destaca lances que levam à Defesa Siciliana e permite solicitar análises das posições.")
        st.subheader("Objetivos")
        st.markdown("- Praticar o par 1.e4 / ...c5\n- Reconhecer transposições para linhas da Siciliana\n- Consolidar padrões táticos e planos típicos")
        st.subheader("Dicas")
        st.markdown("- Comece com 1.e4 para habilitar a resposta ...c5\n- Observe lances marcados com • Siciliana\n- Use a caixa de texto para perguntas específicas")
        st.subheader("Atalhos")
        st.markdown("- Botões para copiar histórico e lances disponíveis\n- Desfazer lance a qualquer momento")



if __name__ == "__main__":
    main()
