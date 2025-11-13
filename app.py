import streamlit as st
from groq import Groq
import time
import random
import json
from datetime import datetime

# Page configuration
st.set_page_config(page_title="AI Learning Agent", page_icon="🤖", layout="wide")

# Initialize session state
if 'game_history' not in st.session_state:
    st.session_state.game_history = []
if 'current_strategy' not in st.session_state:
    st.session_state.current_strategy = "No strategy yet. Make random moves and learn from outcomes."
if 'statistics' not in st.session_state:
    st.session_state.statistics = {'wins': 0, 'losses': 0, 'draws': 0, 'best_streak': 0, 'current_streak': 0}
if 'is_training' not in st.session_state:
    st.session_state.is_training = False
if 'current_board' not in st.session_state:
    st.session_state.current_board = ['' for _ in range(9)]
if 'api_key' not in st.session_state:
    st.session_state.api_key = ''
if 'commentary' not in st.session_state:
    st.session_state.commentary = []
if 'current_game_moves' not in st.session_state:
    st.session_state.current_game_moves = []

# Helper Functions
def initialize_board():
    return ['' for _ in range(9)]

def make_move(board, position, player):
    new_board = board.copy()
    new_board[position] = player
    return new_board

def check_winner(board):
    # Check rows, columns, and diagonals
    winning_combinations = [
        [0, 1, 2], [3, 4, 5], [6, 7, 8],  # rows
        [0, 3, 6], [1, 4, 7], [2, 5, 8],  # columns
        [0, 4, 8], [2, 4, 6]  # diagonals
    ]
    
    for combo in winning_combinations:
        if board[combo[0]] == board[combo[1]] == board[combo[2]] != '':
            return board[combo[0]]
    
    if '' not in board:
        return 'draw'
    
    return None

def get_available_positions(board):
    return [i for i, val in enumerate(board) if val == '']

def board_to_string(board):
    display = []
    for i in range(0, 9, 3):
        row = []
        for j in range(3):
            pos = i + j
            if board[pos] == 'X':
                row.append('X')
            elif board[pos] == 'O':
                row.append('O')
            else:
                row.append(str(pos))
        display.append(' | '.join(row))
    return '\n---------\n'.join(display)

# Agent Functions
def player_agent_move(board, game_history, strategy, api_key):
    """Player Agent: Makes strategic moves using Groq AI"""
    try:
        client = Groq(api_key=api_key)
        available = get_available_positions(board)
        
        # Create history summary
        recent_games = game_history[-10:] if len(game_history) > 10 else game_history
        history_summary = f"Played {len(game_history)} games. Recent outcomes: "
        if recent_games:
            outcomes = [g['outcome'] for g in recent_games]
            history_summary += f"Wins: {outcomes.count('win')}, Losses: {outcomes.count('loss')}, Draws: {outcomes.count('draw')}"
        else:
            history_summary = "No games played yet."
        
        prompt = f"""You are an expert Tic-Tac-Toe player. Analyze the current board state and choose the best move.

Consider:
- Winning moves (can you win this turn?)
- Blocking moves (can opponent win next turn?)
- Strategic positions (center is strongest, then corners, then edges)
- Past game patterns: {history_summary}
- Current strategy: {strategy}

Board state:
{board_to_string(board)}

Available positions: {available}
You are playing as X.

Respond with ONLY the position number ({min(available)}-{max(available)}) for your move. No explanation."""

        completion = client.chat.completions.create(
            model="openai/gpt-oss-120b",
            messages=[
                {"role": "system", "content": "You are a Tic-Tac-Toe expert. Always respond with only a single number."},
                {"role": "user", "content": prompt}
            ],
            temperature=0.7,
            max_tokens=10
        )
        
        response = completion.choices[0].message.content.strip()
        # Extract number from response
        for char in response:
            if char.isdigit():
                move = int(char)
                if move in available:
                    return move
        
        # Fallback to random if parsing fails
        return random.choice(available)
    
    except Exception as e:
        st.error(f"Player Agent error: {e}")
        return random.choice(available)

def critic_agent_analyze(game_data, api_key):
    """Critic Agent: Evaluates completed games"""
    try:
        client = Groq(api_key=api_key)
        
        prompt = f"""You are a game analyst. Review this completed Tic-Tac-Toe game and evaluate the AI's performance.

Game outcome: {game_data['outcome']}
Number of moves: {len(game_data['moves'])}
Final board:
{board_to_string(game_data['final_board'])}

Analyze:
1. Which moves were strong? Which were weak?
2. Were there missed winning opportunities?
3. Did the AI block opponent effectively?
4. Overall game quality score (1-10)

Provide concise analysis in 2-3 sentences."""

        completion = client.chat.completions.create(
            model="openai/gpt-oss-120b",
            messages=[
                {"role": "system", "content": "You are an expert game analyst. Be concise and insightful."},
                {"role": "user", "content": prompt}
            ],
            temperature=0.7,
            max_tokens=150
        )
        
        return completion.choices[0].message.content.strip()
    
    except Exception as e:
        return f"Analysis unavailable: {str(e)}"

def coach_agent_update_strategy(game_history, api_key):
    """Coach Agent: Updates strategy every 10 games"""
    try:
        client = Groq(api_key=api_key)
        
        stats = st.session_state.statistics
        wins = stats['wins']
        losses = stats['losses']
        draws = stats['draws']
        total = wins + losses + draws
        
        # Analyze patterns
        winning_games = [g for g in game_history if g['outcome'] == 'win']
        losing_games = [g for g in game_history if g['outcome'] == 'loss']
        
        prompt = f"""You are an AI coach analyzing {len(game_history)} Tic-Tac-Toe games.

Game statistics:
- Total games: {total}
- Wins: {wins} ({wins/total*100:.1f}% if total else 0)
- Losses: {losses} ({losses/total*100:.1f}% if total else 0)
- Draws: {draws} ({draws/total*100:.1f}% if total else 0)

Recent performance: Last 10 games had {len([g for g in game_history[-10:] if g['outcome'] == 'win'])} wins

Generate an updated strategy with 3-5 key principles the AI should follow to improve.
Focus on concrete tactical advice for Tic-Tac-Toe.
Format as a clear, actionable strategy statement."""

        completion = client.chat.completions.create(
            model="openai/gpt-oss-120b",
            messages=[
                {"role": "system", "content": "You are an expert Tic-Tac-Toe coach. Provide clear, actionable strategies."},
                {"role": "user", "content": prompt}
            ],
            temperature=0.8,
            max_tokens=200
        )
        
        return completion.choices[0].message.content.strip()
    
    except Exception as e:
        return st.session_state.current_strategy

def narrator_agent_comment(game_state, move, stats, api_key):
    """Narrator Agent: Provides live commentary"""
    try:
        client = Groq(api_key=api_key)
        
        total_games = stats['wins'] + stats['losses'] + stats['draws']
        win_rate = (stats['wins'] / total_games * 100) if total_games > 0 else 0
        
        prompt = f"""You are an excited sports commentator narrating an AI learning to play Tic-Tac-Toe.

Current situation: Game #{total_games + 1}
AI's latest move: Position {move}
Current win rate: {win_rate:.1f}%
Win streak: {stats['current_streak']}

Provide exciting 1-2 sentence commentary about this moment. Be enthusiastic and insightful!"""

        completion = client.chat.completions.create(
            model="openai/gpt-oss-120b",
            messages=[
                {"role": "system", "content": "You are an energetic sports commentator. Keep it brief and exciting!"},
                {"role": "user", "content": prompt}
            ],
            temperature=0.9,
            max_tokens=80
        )
        
        return completion.choices[0].message.content.strip()
    
    except Exception as e:
        return f"The AI makes its move at position {move}!"

def opponent_move(board):
    """Simple opponent with basic strategy"""
    available = get_available_positions(board)
    
    # 40% chance of random move (to allow AI to learn)
    if random.random() < 0.4:
        return random.choice(available)
    
    # Check if opponent can win
    for pos in available:
        test_board = make_move(board, pos, 'O')
        if check_winner(test_board) == 'O':
            return pos
    
    # Check if need to block
    for pos in available:
        test_board = make_move(board, pos, 'X')
        if check_winner(test_board) == 'X':
            return pos
    
    # Take center if available
    if 4 in available:
        return 4
    
    # Take corner
    corners = [0, 2, 6, 8]
    available_corners = [c for c in corners if c in available]
    if available_corners:
        return random.choice(available_corners)
    
    return random.choice(available)

def play_single_game(api_key, strategy, game_history):
    """Play one complete game"""
    board = initialize_board()
    moves = []
    
    game_container = st.empty()
    
    while True:
        # AI's turn (X)
        available = get_available_positions(board)
        if not available:
            break
            
        ai_move = player_agent_move(board, game_history, strategy, api_key)
        board = make_move(board, ai_move, 'X')
        moves.append(('X', ai_move))
        
        # Show board
        with game_container.container():
            render_board(board)
        
        # Check winner
        winner = check_winner(board)
        if winner:
            break
        
        time.sleep(0.3)
        
        # Opponent's turn (O)
        available = get_available_positions(board)
        if not available:
            break
            
        opp_move = opponent_move(board)
        board = make_move(board, opp_move, 'O')
        moves.append(('O', opp_move))
        
        # Show board
        with game_container.container():
            render_board(board)
        
        # Check winner
        winner = check_winner(board)
        if winner:
            break
        
        time.sleep(0.3)
    
    # Determine outcome
    if winner == 'X':
        outcome = 'win'
    elif winner == 'O':
        outcome = 'loss'
    else:
        outcome = 'draw'
    
    game_data = {
        'moves': moves,
        'final_board': board,
        'outcome': outcome,
        'timestamp': datetime.now().isoformat()
    }
    
    return game_data

# UI Components
def render_board(board):
    """Render the Tic-Tac-Toe board"""
    st.markdown("### 🎮 Game Board")
    
    for i in range(0, 9, 3):
        cols = st.columns(3)
        for j in range(3):
            pos = i + j
            with cols[j]:
                if board[pos] == 'X':
                    st.markdown(f"<div style='text-align: center; font-size: 60px; padding: 20px; background-color: #e3f2fd; border-radius: 10px;'>❌</div>", unsafe_allow_html=True)
                elif board[pos] == 'O':
                    st.markdown(f"<div style='text-align: center; font-size: 60px; padding: 20px; background-color: #ffebee; border-radius: 10px;'>⭕</div>", unsafe_allow_html=True)
                else:
                    st.markdown(f"<div style='text-align: center; font-size: 30px; padding: 20px; background-color: #f5f5f5; border-radius: 10px; color: #999;'>{pos}</div>", unsafe_allow_html=True)

def render_statistics(stats):
    """Render statistics"""
    total = stats['wins'] + stats['losses'] + stats['draws']
    win_rate = (stats['wins'] / total * 100) if total > 0 else 0
    
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.metric("Total Games", total)
    with col2:
        st.metric("Wins", stats['wins'], delta=f"{win_rate:.1f}%")
    with col3:
        st.metric("Losses", stats['losses'])
    with col4:
        st.metric("Best Streak", stats['best_streak'])

# Main App
def main():
    st.title("🤖 AI Autonomous Game Learning Agent")
    st.markdown("### Watch AI Learn Tic-Tac-Toe from Scratch!")
    
    # Sidebar
    with st.sidebar:
        st.header("⚙️ Configuration")
        
        api_key = st.text_input("Groq API Key", type="password", value=st.session_state.api_key)
        if api_key:
            st.session_state.api_key = api_key
        
        st.markdown("---")
        st.header("📊 Statistics")
        
        stats = st.session_state.statistics
        total_games = stats['wins'] + stats['losses'] + stats['draws']
        win_rate = (stats['wins'] / total_games * 100) if total_games > 0 else 0
        
        st.metric("Total Games", total_games)
        st.metric("Win Rate", f"{win_rate:.1f}%")
        st.metric("Wins", stats['wins'])
        st.metric("Losses", stats['losses'])
        st.metric("Draws", stats['draws'])
        st.metric("Current Streak", stats['current_streak'])
        
        st.markdown("---")
        
        games_until_update = 10 - (total_games % 10) if total_games > 0 else 10
        st.info(f"🎓 Strategy update in {games_until_update} games")
        
        st.markdown("---")
        
        col1, col2 = st.columns(2)
        with col1:
            if st.button("🚀 Start Training", disabled=not api_key or st.session_state.is_training):
                st.session_state.is_training = True
                st.experimental_rerun()
        
        with col2:
            if st.button("🔄 Reset", disabled=st.session_state.is_training):
                st.session_state.game_history = []
                st.session_state.current_strategy = "No strategy yet. Make random moves and learn from outcomes."
                st.session_state.statistics = {'wins': 0, 'losses': 0, 'draws': 0, 'best_streak': 0, 'current_streak': 0}
                st.session_state.commentary = []
                st.experimental_rerun()
        
        if st.button("⏸️ Stop Training", disabled=not st.session_state.is_training):
            st.session_state.is_training = False
            st.experimental_rerun()
    
    # Main area
    tab1, tab2, tab3 = st.tabs(["🎮 Live Game", "📈 Strategy", "📜 History"])
    
    with tab1:
        col1, col2 = st.columns([2, 1])
        
        with col1:
            board_container = st.container()
            with board_container:
                render_board(st.session_state.current_board)
        
        with col2:
            st.markdown("### 🎙️ Live Commentary")
            commentary_box = st.container()
            with commentary_box:
                if st.session_state.commentary:
                    for comment in st.session_state.commentary[-5:]:
                        st.info(comment)
                else:
                    st.write("Waiting for games to start...")
        
        # Win rate chart
        if len(st.session_state.game_history) > 0:
            st.markdown("### 📊 Learning Progress")
            
            # Calculate rolling win rate
            window_size = 10
            win_rates = []
            for i in range(len(st.session_state.game_history)):
                start_idx = max(0, i - window_size + 1)
                recent = st.session_state.game_history[start_idx:i+1]
                wins = sum(1 for g in recent if g['outcome'] == 'win')
                win_rates.append(wins / len(recent) * 100)
            
            st.line_chart(win_rates)
    
    with tab2:
        st.markdown("### 🎓 Current Strategy")
        st.info(st.session_state.current_strategy)
        
        st.markdown("### 📚 Learning Insights")
        total = len(st.session_state.game_history)
        if total > 0:
            st.write(f"**Games Played:** {total}")
            st.write(f"**Current Phase:** {'🌱 Learning Basics' if total < 10 else '🌿 Developing Strategy' if total < 30 else '🌳 Advanced Play' if total < 50 else '🏆 Master Level'}")
            
            recent_10 = st.session_state.game_history[-10:] if len(st.session_state.game_history) >= 10 else st.session_state.game_history
            recent_wins = sum(1 for g in recent_10 if g['outcome'] == 'win')
            st.write(f"**Recent Performance:** {recent_wins}/{len(recent_10)} wins in last {len(recent_10)} games")
    
    with tab3:
        st.markdown("### 📜 Game History")
        
        if st.session_state.game_history:
            history_display = st.session_state.game_history[-20:][::-1]  # Last 20, newest first
            
            for idx, game in enumerate(history_display):
                outcome_emoji = "🏆" if game['outcome'] == 'win' else "😞" if game['outcome'] == 'loss' else "🤝"
                outcome_color = "green" if game['outcome'] == 'win' else "red" if game['outcome'] == 'loss' else "orange"
                
                with st.expander(f"Game #{len(st.session_state.game_history) - idx} - {outcome_emoji} {game['outcome'].upper()}"):
                    st.markdown(f"**Outcome:** :{outcome_color}[{game['outcome'].upper()}]")
                    st.text(board_to_string(game['final_board']))
        else:
            st.write("No games played yet. Start training to see history!")
    
    # Training loop
    if st.session_state.is_training and st.session_state.api_key:
        with st.spinner("🤖 AI is thinking..."):
            # Play one game
            game_data = play_single_game(
                st.session_state.api_key,
                st.session_state.current_strategy,
                st.session_state.game_history
            )
            
            # Update statistics
            stats = st.session_state.statistics
            if game_data['outcome'] == 'win':
                stats['wins'] += 1
                stats['current_streak'] += 1
                stats['best_streak'] = max(stats['best_streak'], stats['current_streak'])
            elif game_data['outcome'] == 'loss':
                stats['losses'] += 1
                stats['current_streak'] = 0
            else:
                stats['draws'] += 1
                stats['current_streak'] = 0
            
            # Add to history
            st.session_state.game_history.append(game_data)
            st.session_state.current_board = game_data['final_board']
            
            # Critic analysis
            analysis = critic_agent_analyze(game_data, st.session_state.api_key)
            
            # Narrator commentary
            last_move = game_data['moves'][-1] if game_data['moves'] else (None, 0)
            commentary = narrator_agent_comment(
                board_to_string(game_data['final_board']),
                last_move[1],
                stats,
                st.session_state.api_key
            )
            st.session_state.commentary.append(commentary)
            
            # Coach updates strategy every 10 games
            total_games = len(st.session_state.game_history)
            if total_games % 10 == 0 and total_games > 0:
                with st.spinner("🎓 Coach is updating strategy..."):
                    new_strategy = coach_agent_update_strategy(
                        st.session_state.game_history,
                        st.session_state.api_key
                    )
                    st.session_state.current_strategy = new_strategy
                    st.success("✨ Strategy Updated!")
                    time.sleep(1)
            
            time.sleep(0.5)
            st.experimental_rerun()

if __name__ == "__main__":
    main()