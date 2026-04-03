import streamlit as st

st.set_page_config(page_title="Resource Frontier", page_icon="🏕️", layout="centered")

# --- Constants ---
MAX_ROUNDS = 30
PLAYERS = 5
CHARACTERS_PER_PLAYER = 3

RESOURCES = ["Water", "Food", "Metal", "Wood", "Clay"]
COLORS = {
    "Water": "blue",
    "Food": "green",
    "Metal": "grey",
    "Wood": "brown",
    "Clay": "orange"
}

# --- Initialization ---
def init_state():
    if "initialized" not in st.session_state:
        st.session_state.initialized = True
        st.session_state.game_state = "PASS" # 'PASS', 'PLACEMENT', 'CONFIRM_HOME', 'REVEAL', 'END_GAME'
        st.session_state.current_round = 1
        st.session_state.turns_taken = 0
        
        st.session_state.inventories = {
            i: {res: 0 for res in RESOURCES} for i in range(PLAYERS)
        }
        
        # Placements for the current round
        st.session_state.placements = {
            i: {res: 0 for res in RESOURCES + ["At Home"]} for i in range(PLAYERS)
        }
        
        # Temp state for the current player's form
        st.session_state.temp_placements = {res: 0 for res in RESOURCES}
        
        st.session_state.reset_clicks = 0

if "initialized" not in st.session_state:
    init_state()

def hard_reset():
    for key in list(st.session_state.keys()):
        del st.session_state[key]
    init_state()

# --- Game Logic Helpers ---
def get_active_player():
    # Player 1 starts round 1, Player 2 starts round 2, etc.
    first_player = (st.session_state.current_round - 1) % PLAYERS
    return (first_player + st.session_state.turns_taken) % PLAYERS

def next_player():
    st.session_state.turns_taken += 1
    if st.session_state.turns_taken >= PLAYERS:
        st.session_state.game_state = "REVEAL"
        st.session_state.last_totals, st.session_state.last_round_summary = resolve_round()
    else:
        st.session_state.game_state = "PASS"
        # Reset temp placements
        st.session_state.temp_placements = {res: 0 for res in RESOURCES}

def resolve_round():
    # Calculate totals
    totals = {res: 0 for res in RESOURCES}
    for p in range(PLAYERS):
        for res in RESOURCES:
            totals[res] += st.session_state.placements[p][res]
    
    # Calculate rewards and apply
    round_summary = {i: {res: 0 for res in RESOURCES} for i in range(PLAYERS)}
    for res in RESOURCES:
        t = totals[res]
        if t >= 7:
            reward_per_char = 1
        elif t >= 4:
            reward_per_char = 2
        elif t >= 1:
            reward_per_char = 3
        else:
            reward_per_char = 0
            
        for p in range(PLAYERS):
            chars_placed = st.session_state.placements[p][res]
            earned = chars_placed * reward_per_char
            st.session_state.inventories[p][res] += earned
            round_summary[p][res] = earned
            
    return totals, round_summary

def next_round():
    st.session_state.current_round += 1
    if st.session_state.current_round > MAX_ROUNDS:
        st.session_state.game_state = "END_GAME"
    else:
        st.session_state.game_state = "PASS"
        st.session_state.turns_taken = 0
        st.session_state.placements = {
            i: {res: 0 for res in RESOURCES + ["At Home"]} for i in range(PLAYERS)
        }
        st.session_state.temp_placements = {res: 0 for res in RESOURCES}

# --- UI Helpers ---
def render_resource(res, amount):
    if amount > 0:
        return f"<span style='color:{COLORS[res]}; font-weight:bold;'>{res}: {amount}</span>"
    else:
        return f"<span style='color:lightgrey;'>{res}: 0</span>"

def render_inventories():
    st.subheader("Player Inventories")
    tabs = st.tabs([f"Player {i+1}" for i in range(PLAYERS)])
    for i, tab in enumerate(tabs):
        with tab:
            cols = st.columns(len(RESOURCES))
            for col, res in zip(cols, RESOURCES):
                col.markdown(render_resource(res, st.session_state.inventories[i][res]), unsafe_allow_html=True)

# --- Sidebar ---
with st.sidebar:
    st.title("Resource Frontier")
    st.write(f"**Round:** {st.session_state.current_round} / {MAX_ROUNDS}")
    
    st.divider()
    if st.button("Reset Game", type="primary" if st.session_state.reset_clicks == 1 else "secondary"):
        st.session_state.reset_clicks += 1
        if st.session_state.reset_clicks >= 2:
            hard_reset()
            st.rerun()
    if st.session_state.reset_clicks == 1:
        st.warning("Click again to confirm reset. All progress will be lost!")

# --- Main Views ---
if st.session_state.game_state == "PASS":
    st.title(f"Pass to Player {get_active_player() + 1}")
    st.info("Make sure the next player is ready before revealing the screen!")
    if st.button("I am Ready", type="primary"):
        st.session_state.game_state = "PLACEMENT"
        st.rerun()

elif st.session_state.game_state == "PLACEMENT":
    active_p = get_active_player()
    st.title(f"Player {active_p + 1}'s Turn")
    
    render_inventories()
    st.divider()
    
    st.subheader("Assign Characters")
    st.write(f"You have {CHARACTERS_PER_PLAYER} characters to place.")
    
    total_assigned = 0
    # Capture inputs directly in temp_placements
    cols = st.columns(5)
    for col, res in zip(cols, RESOURCES):
        with col:
            st.session_state.temp_placements[res] = st.number_input(
                res, 
                min_value=0, 
                max_value=CHARACTERS_PER_PLAYER, 
                value=st.session_state.temp_placements[res],
                step=1
            )
            total_assigned += st.session_state.temp_placements[res]
    
    remaining = CHARACTERS_PER_PLAYER - total_assigned
    
    if remaining < 0:
        st.error(f"You assigned {-remaining} too many characters! Please reduce your placements.")
    else:
        st.info(f"Characters remaining (At Home): {remaining}")
        if st.button("End Turn", type="primary"):
            if remaining > 0:
                st.session_state.game_state = "CONFIRM_HOME"
                st.rerun()
            else:
                # Commit placements
                st.session_state.placements[active_p] = st.session_state.temp_placements.copy()
                st.session_state.placements[active_p]["At Home"] = 0
                next_player()
                st.rerun()

elif st.session_state.game_state == "CONFIRM_HOME":
    active_p = get_active_player()
    total_assigned = sum(st.session_state.temp_placements.values())
    remaining = CHARACTERS_PER_PLAYER - total_assigned
    
    st.warning(f"You are leaving {remaining} characters at home. They will not collect any resources.")
    st.write("Confirm and pass?")
    
    col1, col2 = st.columns(2)
    with col1:
        if st.button("Confirm", type="primary"):
            st.session_state.placements[active_p] = st.session_state.temp_placements.copy()
            st.session_state.placements[active_p]["At Home"] = remaining
            next_player()
            st.rerun()
    with col2:
        if st.button("Cancel"):
            st.session_state.game_state = "PLACEMENT"
            st.rerun()

elif st.session_state.game_state == "REVEAL":
    st.title(f"Round {st.session_state.current_round} Results")
    
    totals = st.session_state.last_totals
    round_summary = st.session_state.last_round_summary
    
    # Show how many characters were placed on each
    st.subheader("Resource Crowding")
    cols = st.columns(5)
    for col, res in zip(cols, RESOURCES):
        t = totals[res]
        with col:
            res_md = f"<span style='color:{COLORS[res]}; font-weight:bold;'>{res}</span>"
            if t >= 7:
                yield_val = 1
                color = "red"
            elif t >= 4:
                yield_val = 2
                color = "orange"
            elif t >= 1:
                yield_val = 3
                color = "green"
            else:
                yield_val = 0
                color = "grey"
            st.markdown(f"{res_md}<br>Total Chars: **{t}**<br>Yield: <span style='color:{color}'>{yield_val} / char</span>", unsafe_allow_html=True)
            
    st.divider()
    st.subheader("Player Hauls")
    for p in range(PLAYERS):
        has_earned = any(round_summary[p][res] > 0 for res in RESOURCES)
        if has_earned:
            earn_strs = [render_resource(res, round_summary[p][res]) for res in RESOURCES if round_summary[p][res] > 0]
            st.markdown(f"**Player {p+1}:** " + " | ".join(earn_strs), unsafe_allow_html=True)
        else:
            st.markdown(f"**Player {p+1}:** *Nothing collected.*", unsafe_allow_html=True)
            
    st.divider()
    render_inventories()
    
    if st.button("Next Round", type="primary"):
        next_round()
        st.rerun()

elif st.session_state.game_state == "END_GAME":
    st.title("Game Over!")
    st.header("Final Scoreboard")
    
    render_inventories()
    
    st.divider()
    st.balloons()
    if st.button("Play Again", type="primary"):
        hard_reset()
        st.rerun()
