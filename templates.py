# templates.py

MAIN_TEMPLATE = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=yes">
    <title>bitpesa – Aviator</title>
    <script src="https://cdn.socket.io/4.5.0/socket.io.min.js"></script>
    <script src="https://cdn.tailwindcss.com"></script>
    <link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.0.0-beta3/css/all.min.css">
    <meta name="csrf-token" content="{{ session['csrf_token'] }}">
    <style>
        * { box-sizing: border-box; }
        body {
            background: #0a0a0a !important;
            font-family: 'Inter', sans-serif;
            display: flex;
            flex-direction: column;
            height: 100vh;
            overflow: hidden;
            margin: 0;
            color: #fff;
        }
        #matrixCanvas {
            position: fixed;
            top: 0;
            left: 0;
            width: 100%;
            height: 100%;
            z-index: -1;
            pointer-events: none;
            opacity: 0.15;
        }
        /* New grid layout – more compact, without chat panel */
        .main-layout {
            flex: 1;
            overflow: auto;
            display: grid;
            grid-template-columns: 280px 1fr;  /* widened left column */
            gap: 15px;
            padding: 15px;
            box-sizing: border-box;
            max-width: 1400px;
            margin: 0 auto;
            width: 100%;
        }
        @media (max-width: 1100px) {
            .main-layout {
                grid-template-columns: 1fr;
            }
        }
        /* Panel cards with hover effect */
        .panel-card {
            transition: transform 0.2s, box-shadow 0.2s;
            background: #1a1a1a !important;
            border: 1px solid #1a1a1a !important; /* changed from #6b7280 to dark */
        }
        .panel-card:hover {
            transform: translateY(-3px);
            box-shadow: 0 10px 20px rgba(0,0,0,0.3);
        }
        /* Game canvas container – smaller height */
        .graph-container {
            background: #1e293b;
            border-radius: 0.5rem;
            width: 100%;
            height: 200px;
            box-shadow: 0 4px 6px rgba(0,0,0,0.3);
            position: relative;
            overflow: hidden;
            border: 1px solid #1a1a1a !important; /* changed from #6b7280 to dark */
        }
        canvas {
            position: absolute;
            top: 0;
            left: 0;
            width: 100%;
            height: 100%;
            display: block;
            z-index: 2;
        }
        .multiplier-row { display: flex; gap: 0.5rem; overflow-x: auto; padding: 0.5rem; background: #1a1a1a; border-radius: 9999px; border: 1px solid #1a1a1a; } /* border dark */
        .multiplier-item { background: #2a2a2a; padding: 0.25rem 0.75rem; border-radius: 9999px; color: #ffa0c1; font-weight: bold; white-space: nowrap; }
        .bet-table { width: 100%; border-collapse: collapse; font-size: 0.875rem; }
        .bet-table th { text-align: left; color: #94a3b8; font-weight: 500; padding: 0.5rem 0; }
        .bet-table td { color: #f1f5f9; padding: 0.25rem 0; }
        .bet-table td:last-child { text-align: right; }
        .cashout-highlight { color: #00D084; font-weight: 600; } /* green for wins */
        .drawer { position: fixed; top: 0; right: -300px; width: 300px; height: 100%; background: #1a1a1a; transition: right 0.3s; padding: 2rem; z-index: 50; overflow-y: auto; border-left: 1px solid #1a1a1a; } /* border dark */
        .drawer.open { right: 0; }
        .drawer a { display: block; color: #f1f5f9; padding: 0.75rem 0; border-bottom: 1px solid #4a5568; text-decoration: none; }
        .drawer a:hover { color: #ff5e7d; } /* pink hover (kept as accent) */
        .tab { cursor: pointer; padding: 0.5rem 1rem; border-radius: 0.25rem; background: #2a2a2a; color: #fff; } /* changed from #ff5e7d to dark */
        .tab.active { background: #6b21a8 !important; color: white !important; } /* dark purple */
        .tab:hover { opacity: 0.9; }
        .bet-row { cursor: pointer; }
        .bet-row.my-bet { background: #1e3a5f; }
        /* sound, music, animation, logout, menu, wallet buttons – dark background, white text */
        .sound-btn, #logoutBtn, #walletPopupBtn, #menuBtn {
            background: #1a1a1a !important;
            color: white !important;
            border: 1px solid #4b5563;
        }
        .bet-slip { background: #1a1a1a; border-radius: 0.5rem; padding: 1rem; border: 1px solid #1a1a1a; } /* border dark */
        .bet-slip input { background: #2a2a2a; border: 1px solid #9d65ff; color: white; }
        .quick-bet { background: #1a1a1a; color: #f1f5f9; padding: 0.5rem 1rem; border-radius: 0.25rem; font-weight: 500; border: 1px solid #1a1a1a; } /* border dark */
        .quick-bet:hover { background: #2a2a2a; }
        .spinner { border: 4px solid rgba(255,255,255,0.1); border-top: 4px solid #ff3b3b; border-radius: 50%; width: 60px; height: 60px; animation: spin 1s linear infinite; } /* red spinner */
        @keyframes spin { 0% { transform: rotate(0deg); } 100% { transform: rotate(360deg); } }
        .canvas-container { position: relative; }
        .waiting-overlay { position: absolute; top: 0; left: 0; width: 100%; height: 100%; display: flex; justify-content: center; align-items: center; pointer-events: none; }
        .avatar { display: inline-block; width: 24px; height: 24px; border-radius: 50%; background: #4f3a6b; text-align: center; line-height: 24px; margin-right: 4px; }
        .bet-label { color: #94a3b8; font-size: 0.75rem; text-transform: uppercase; letter-spacing: 0.05em; }
        .bet-amount-input { width: 100%; padding: 0.5rem; background: #2a2a2a; border: 1px solid #9d65ff; border-radius: 0.25rem; color: white; }
        .bet-amount-input:focus { outline: none; border-color: #ff5e7d; } /* pink focus */
        .cashout-cell { display: flex; flex-direction: column; }
        .cashout-amount { font-weight: 600; }
        .cashout-multiplier { font-size: 0.75rem; color: #94a3b8; }
        /* Toast container – red popup */
        #toast-container { position: fixed; top: 20px; right: 20px; z-index: 100; }
        .toast { background: #ff3b3b; border-left: 4px solid #ef4444; padding: 1rem; border-radius: 0.25rem; margin-bottom: 0.5rem; box-shadow: 0 4px 6px rgba(0,0,0,0.3); color: white; max-width: 300px; }
        /* Round history table */
        .history-table { width: 100%; border-collapse: collapse; font-size: 0.8rem; }
        .history-table td { padding: 0.2rem 0.4rem; border: 1px solid #4a5568; text-align: center; color: white !important; background: #2a2a2a; }
        .compress-btn { background: #1a1a1a; color: white; padding: 0.2rem 0.5rem; border-radius: 0.25rem; cursor: pointer; font-size: 0.8rem; border: 1px solid #4b5563; } /* dark background, white text */
        /* Enlarged place bet button – now light green (#2cff00) */
        .place-bet-btn { background: linear-gradient(45deg, #ff5e7d, #9d65ff); font-size: 1.2rem; padding: 0.8rem; border-radius: 0.75rem; font-weight: bold; transition: transform 0.2s; } /* not used, we have .bet-button */
        .place-bet-btn:hover { transform: scale(1.02); }
        /* Toggle switches - used for auto mode */
        .toggle-switch { position: relative; display: inline-block; width: 44px; height: 22px; margin: 0 5px; }
        .toggle-switch input { opacity: 0; width: 0; height: 0; }
        .slider { position: absolute; cursor: pointer; top: 0; left: 0; right: 0; bottom: 0; background-color: #4a5568; transition: .3s; border-radius: 22px; }
        .slider:before { position: absolute; content: ""; height: 18px; width: 18px; left: 2px; bottom: 2px; background-color: white; transition: .3s; border-radius: 50%; }
        input:checked + .slider { background-color: #00D084; } /* green when checked */
        input:checked + .slider:before { transform: translateX(22px); }
        .toggle-label { color: #94a3b8; font-size: 0.9rem; margin: 0 10px 0 5px; }
        /* Container for human avatars - tiny, same size as emojis */
        .avatar-container {
            display: inline-flex;
            align-items: center;
            justify-content: center;
            width: 24px;
            height: 24px;
            border-radius: 50%;
            background: #4a5568; /* neutral gray */
            margin-right: 6px;
            font-size: 0.9rem;
            box-shadow: 0 2px 4px rgba(0,0,0,0.3);
            color: white;
        }
        .avatar-container.purple { background: #9d65ff; } /* purple */
        .avatar-container.magenta { background: #ff5e7d; }  /* pinkish for female */
        /* Mobile responsiveness */
        @media (max-width: 768px) {
            .flex-col-reverse-mobile { flex-direction: column-reverse; }
            .lg\\:w-2\\/4, .lg\\:w-1\\/4 { width: 100%; }
            .bet-slip input { font-size: 16px; } /* prevent zoom on iOS */
        }

        /* ---------- AVIATOR.HTML ADDED STYLES ---------- */
        /* ---------- RESET & GLOBAL ---------- */
        * {
            margin: 0;
            padding: 0;
            box-sizing: border-box;
            font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
            user-select: none;
        }
        body {
            background: #0a0a0a !important;
            display: flex;
            justify-content: center;
            align-items: center;
            min-height: 100vh;
        }
        .game-container {
            width: 100%;
            max-width: 1200px;
            padding: 8px;
        }

        /* ---------- TOP HEADER (NEW) ---------- */
        .top-header {
            display: flex;
            justify-content: flex-end;
            align-items: center;
            gap: 10px;
            padding: 8px 16px;
            background: transparent;
            margin-bottom: 8px;
            flex-wrap: wrap;
        }
        .top-header .sound-btn, .top-header #logoutBtn, .top-header #balanceDisplayTop, .top-header #walletPopupBtn, .top-header #menuBtn {
            padding: 8px 30px;  /* lengthened */
            border-radius: 30px;
            background: #1a1a1a; /* changed from #ff5e7d to dark */
            color: white;
            border: 1px solid #4b5563;
            font-size: 0.9rem;
            cursor: pointer;
        }
        .top-header #balanceDisplayTop {
            background: #2d3748;
            color: #ffa0c1; /* pinkish */
            font-weight: bold;
        }
        .top-header #walletPopupBtn {
            background: #1a1a1a; /* dark */
            width: 40px; height: 40px;
            padding: 0;
            display: inline-flex;
            align-items: center;
            justify-content: center;
            font-size: 1.5rem;
        }
        .top-header #menuBtn {
            background: #1a1a1a; /* dark */
            font-size: 1.5rem;
            padding: 8px 20px;
        }

        /* ---------- JACKPOT BAR ---------- */
        .jackpot-bar {
            background: #0a0a0a; /* dark as hell */
            border-radius: 60px;
            padding: 10px 20px;
            margin-bottom: 12px;
            display: flex;
            align-items: center;
            border: 1px solid #6b21a8; /* dark purple */
            box-shadow: 0 8px 0 #1a1a2a;
        }
        .jackpot-icon {
            background: #f8b83e; /* yellow */
            color: #0b0e1a;
            font-weight: 900;
            font-size: 1rem;
            padding: 4px 14px;
            border-radius: 40px;
            margin-right: 20px;
            box-shadow: inset 0 -3px 0 #b57c1a;
        }
        .jackpot-text {
            color: white;
            font-weight: 700;
            font-size: 1.3rem;
            letter-spacing: 1px;
        }
        .jackpot-text span {
            color: #f8b83e; /* yellow */
            font-size: 1.5rem;
            margin-left: 10px;
        }

        /* ---------- HISTORY STRIP ---------- */
        .history-strip {
            display: flex;
            gap: 4px;
            flex-wrap: wrap;
            margin-bottom: 12px;
            background: #1a1a1a;
            padding: 8px 12px;
            border-radius: 40px;
            border: 1px solid #1a1a1a; /* changed from pink to dark */
        }
        .history-pill {
            font-weight: 700;
            font-size: 0.8rem;
            padding: 4px 10px;
            border-radius: 40px;
            box-shadow: inset 0 -2px 0 #4a5568;
            border: 1px solid #5a6b8f;
            color: white;
            background: #111; /* dark background */
        }
        .history-pill.latest {
            box-shadow: 0 0 12px #ffb34777;
        }

        /* ---------- GAME AREA ---------- */
        .game-area {
            position: relative;
            background: #1a1a1a;   /* dark background */
            border: 3px solid #1a1a1a; /* changed from pink to dark */
            border-radius: 40px;
            height: 280px;          /* reduced height */
            margin-bottom: 16px;
            overflow: hidden;
            box-shadow: 0 12px 0 #0f1422;
        }

        /* ---------- INNER GRAPH CONTAINER ---------- */
        .graph-container {
            position: absolute;
            top: 20px;
            left: 20px;
            width: calc(100% - 40px);
            height: calc(100% - 40px);
            border: 2px solid #1a1a1a; /* changed from pink to dark */
            border-radius: 0;
            z-index: 5;
            overflow: hidden;
            background: #000000;
        }
        canvas {
            position: absolute;
            top: 0;
            left: 0;
            width: 100%;
            height: 100%;
            display: block;
            z-index: 2;
        }
        .plane-icon {
            position: absolute;
            width: 80px;
            height: 80px;
            z-index: 20;
            pointer-events: none;
            filter: drop-shadow(0 0 8px #222);
            transition: transform 0.03s linear;
        }
        .plane-icon img {
            width: 100%;
            height: 100%;
            object-fit: contain;
        }
        .multiplier-big {
            position: absolute;
            top: 50%;
            left: 50%;
            transform: translate(-50%, -50%);
            font-size: 5rem;
            font-weight: 900;
            color: white;
            text-shadow: 0 0 20px #ff5e7d;
            letter-spacing: 0.1em;
            z-index: 30;
            background: transparent;
            display: none;
            white-space: nowrap;
        }

        .radar-icon {
            position: absolute;
            width: 120px;
            height: 120px;
            top: 50%;
            left: 50%;
            transform: translate(-50%, -50%);
            z-index: 25;
            display: none;
            pointer-events: none;
            animation: spin 2s linear infinite;
        }
        .radar-icon img {
            width: 100%;
            height: 100%;
            object-fit: contain;
        }
        @keyframes spin {
            0% { transform: translate(-50%, -50%) rotate(0deg); }
            100% { transform: translate(-50%, -50%) rotate(360deg); }
        }

        .waiting-text {
            position: absolute;
            top: 50%;
            left: 50%;
            transform: translate(-50%, -50%);
            font-size: 1.5rem;
            font-weight: 800;
            color: white;
            text-shadow: 0 0 10px #ff5e7d;
            z-index: 35;
            white-space: nowrap;
            display: none;
            letter-spacing: 3px;
            text-align: center;
        }
        .waiting-progress-container {
            position: absolute;
            bottom: 30%;
            left: 50%;
            transform: translateX(-50%);
            width: 160px;
            height: 4px;
            background: #2a2a2a;
            border-radius: 2px;
            z-index: 36;
            display: none;
            overflow: hidden;
            box-shadow: 0 0 8px #ff5e7d; /* pink (kept as accent) */
        }
        .waiting-progress {
            height: 100%;
            width: 100%;
            background: #ff5e7d; /* pink (kept as accent) */
            transition: width 0.1s linear;
        }
        .flew-away {
            position: absolute;
            top: 35%;
            left: 50%;
            transform: translate(-50%, -50%);
            color: #f8b83e; /* yellow */
            font-size: 3rem;
            font-weight: 900;
            text-shadow: 0 0 40px red, 0 0 80px orange;
            z-index: 40;
            background: transparent;
            border: none;
            backdrop-filter: none;
            padding: 0;
            white-space: nowrap;
            display: none;
            letter-spacing: 6px;
            box-shadow: none;
            text-align: center;
        }
        .flew-away .crash-multiplier {
            font-size: 2rem;
            color: #ff0000;
            display: block;
            margin-top: 10px;
            text-shadow: none;
        }

        /* ---------- AXIS DOTS ---------- */
        .axis-dots {
            position: absolute;
            top: 0;
            left: 0;
            width: 100%;
            height: 100%;
            pointer-events: none;
            z-index: 10;
        }
        .dot {
            position: absolute;
            width: 6px;
            height: 6px;
            border-radius: 50%;
            transform: translate(-50%, -50%);
        }
        .dot-blue { background: #5a8cff; }
        .dot-white { background: #ffffff; }

        /* ---------- NEW BETTING PANELS LAYOUT – Horizontal cards ---------- */
        .betting-row {
            display: flex;
            gap: 20px;
            align-items: stretch;
            margin-bottom: 12px;
        }
        .bet-card {
            background: #1a1a1a !important;
            border-radius: 30px;
            border: 2px solid #1a1a1a !important; /* changed from pink to dark */
            flex: 1 1 0;
            min-width: 0; /* allow shrinking */
            padding: 12px 16px;
            box-shadow: 0 8px 0 #0f1422;
            display: flex;
            flex-direction: row; /* horizontal layout */
            align-items: center;
            gap: 12px;
            height: auto; /* reduced height */
        }
        /* Left section of card (controls) */
        .bet-controls {
            flex: 1;
        }
        /* Right section (button) */
        .bet-button-wrapper {
            flex-shrink: 0;
        }
        /* Square bet button – now light green (#2cff00) */
        .bet-button {
            background: #2cff00 !important; /* light green */
            border: 2px solid #f8b83e; /* yellow border */
            border-radius: 20px; /* slightly rounded square */
            width: 100px;
            height: 100px;
            font-size: 1.2rem;
            font-weight: 900;
            color: black; /* better contrast on light green */
            text-transform: uppercase;
            box-shadow: 0 6px 0 #008f00, 0 0 20px rgba(44,255,0,0.6);
            transition: 0.05s linear;
            cursor: pointer;
            display: flex;
            flex-direction: column;
            align-items: center;
            justify-content: center;
            line-height: 1.2;
            position: relative;
        }
        .bet-button .multiplier-digit {
            font-weight: 900;
            font-size: 1.4rem;
            color: #f8b83e; /* yellow */
        }
        .bet-button:active {
            transform: translateY(4px);
            box-shadow: 0 2px 0 #008f00;
        }
        /* Red wait state for bet button */
        .bet-button.waiting {
            background: #ff3b3b !important;
            box-shadow: 0 6px 0 #a01a1a;
            border-color: #fff;
        }
        .cashout-mode {
            background: #00D084 !important; /* green for cashout */
            box-shadow: 0 6px 0 #0e8b4e;
            border-color: #a0ffc0;
        }
        /* Loading spinner on bet button */
        .bet-button .spinner-small {
            border: 2px solid rgba(255,255,255,0.3);
            border-top: 2px solid #fff;
            border-radius: 50%;
            width: 20px;
            height: 20px;
            animation: spin 1s linear infinite;
            position: absolute;
            top: 50%;
            left: 50%;
            transform: translate(-50%, -50%);
        }
        /* Adjust control sizes */
        .bet-header {
            display: flex;
            align-items: center;
            gap: 8px;
            margin-bottom: 8px;
        }
        .bet-header h2 {
            color: white;
            font-size: 1.1rem;
            font-weight: 700;
            background: #2a2a2a;
            padding: 2px 12px;
            border-radius: 40px;
            border: 1px solid #1a1a1a; /* changed from pink to dark */
        }
        .bet-header .badge {
            color: #ffa0c1;
            font-weight: 600;
            background: #2a2a2a;
            padding: 2px 10px;
            border-radius: 30px;
            font-size: 0.8rem;
            border: 1px solid #9d65ff; /* purple kept */
        }
        .first-row {
            display: flex;
            gap: 6px;
            margin-bottom: 6px;
        }
        .first-row .btn-special {
            background: #2a2a2a;
            color: white;
            font-weight: 700;
            font-size: 1rem;
            padding: 4px 0;
            border-radius: 30px;
            border: 1px solid #1a1a1a; /* changed from pink to dark */
            box-shadow: 0 4px 0 #1a1a2a;
            cursor: pointer;
            transition: 0.05s linear;
            flex: 1;
            text-align: center;
        }
        .first-row .btn-special:active {
            transform: translateY(3px);
            box-shadow: 0 1px 0 #1a1a2a;
        }
        .first-row .auto-multiplier-display {
            background: #2a2a2a;
            border: 1px solid #f8b83e;
            color: #f8b83e;
            font-size: 1rem;
            font-weight: 800;
            padding: 4px 8px;
            border-radius: 30px;
            min-width: 60px;
            text-align: center;
        }
        .chips {
            display: flex;
            gap: 6px;
            margin-bottom: 0;
            flex-wrap: wrap;
        }
        .chip {
            background: #2a2a2a;
            color: white;
            font-weight: 700;
            font-size: 0.9rem;
            padding: 4px 8px;
            border-radius: 30px;
            border: 1px solid #1a1a1a; /* changed from pink to dark */
            box-shadow: 0 3px 0 #1a1a2a;
            cursor: pointer;
            transition: 0.05s linear;
            flex: 1;
            text-align: center;
        }
        .chip:active {
            transform: translateY(2px);
            box-shadow: 0 1px 0 #1a1a2a;
        }
        .chip.amount-chip {
            background: #2a2a2a;
            color: #f8b83e;
            cursor: default;
            box-shadow: inset 0 -2px 0 #4a5568;
            border-color: #1a1a1a; /* changed from pink to dark */
        }
        .chip.amount-chip:active {
            transform: none;
        }
        .auto-toggle {
            display: flex;
            align-items: center;
            margin-bottom: 6px;
        }
        .auto-toggle span {
            margin-right: 8px;
            color: #94a3b8;
            font-size: 0.8rem;
        }
        .balance-footer {
            margin-top: 8px;
            text-align: right;
            grid-column: 2; /* place under right card */
        }
        .balance-box {
            display: inline-block;
            background: #1a1a2a;
            border-radius: 40px;
            padding: 6px 24px;
            font-size: 1.2rem;
            font-weight: 800;
            color: #ffa0c1;
            border: 1px solid #1a1a1a; /* changed from pink to dark */
        }
        .balance-box span {
            color: white;
            font-size: 1.5rem;
            margin-left: 12px;
        }
        /* Footer */
        .game-footer {
            text-align: center;
            margin-top: 16px;
            padding: 10px;
            font-size: 13px;
            color: #aaa;
            background: #1a1a1a;
            border-radius: 40px;
            border: 1px solid #1a1a1a; /* changed from pink to dark */
            width: 100%;
        }
        .game-footer .check-icon {
            color: #00D084; /* green */
            font-size: 16px;
        }
        .game-footer strong {
            color: #ffa0c1;
        }
        /* Modal styles (unchanged) */
        .modal {
            display: none;
            position: fixed;
            top: 0; left: 0; width: 100%; height: 100%;
            background: rgba(0,0,0,0.7);
            z-index: 1000;
            align-items: center;
            justify-content: center;
        }
        .modal-content {
            background: #1a1a1a;
            border-radius: 30px;
            border: 2px solid #1a1a1a; /* changed from pink to dark */
            max-width: 500px;
            width: 90%;
            padding: 20px;
            position: relative;
            color: white;
        }
        .modal-close {
            position: absolute;
            top: 10px; right: 15px;
            font-size: 24px;
            cursor: pointer;
            color: #94a3b8;
        }
        .wallet-row {
            display: flex;
            justify-content: space-between;
            margin: 10px 0;
            padding: 5px 0;
            border-bottom: 1px solid #4a5568;
        }
        .wallet-balance {
            font-size: 2rem;
            color: #00D084; /* green */
        }
        .wallet-buttons {
            display: flex;
            gap: 10px;
            margin: 15px 0;
        }
        .wallet-btn {
            background: #00D084; /* green */
            color: black;
            padding: 10px 20px;
            border-radius: 40px;
            font-weight: bold;
            cursor: pointer;
            text-align: center;
            flex: 1;
        }
        .wallet-btn.outline {
            background: transparent;
            border: 1px solid #1a1a1a; /* changed from pink to dark */
            color: white;
        }
        .tax-note {
            font-size: 0.8rem;
            color: #aaa;
            margin-top: 15px;
        }
        .leaderboard-table {
            width: 100%;
            margin: 10px 0;
        }
        .leaderboard-table td {
            padding: 4px 0;
        }
        .leaderboard-table .rank {
            color: #94a3b8;
        }
        .leaderboard-table .player {
            color: white;
        }
        .leaderboard-table .cashout {
            color: #00D084; /* green */
            text-align: right;
        }
        .winner-highlight {
            background: #1a1a1a;
            padding: 8px;
            border-radius: 20px;
            margin-top: 10px;
            border: 1px solid #1a1a1a; /* changed from pink to dark */
        }
        .jackpot-clickable {
            cursor: pointer;
        }
        .jackpot-clickable:hover {
            opacity: 0.8;
        }
        /* Deposit instructions modal */
        .deposit-instructions {
            max-height: 400px;
            overflow-y: auto;
            padding-right: 10px;
        }
        .deposit-instructions h3 {
            color: #ff5e7d; /* pink */
            margin: 15px 0 5px;
        }
        .deposit-instructions ul {
            list-style-type: none;
            padding-left: 0;
        }
        .deposit-instructions li {
            margin: 8px 0;
            padding-left: 20px;
            position: relative;
        }
        .deposit-instructions li:before {
            content: "👉";
            position: absolute;
            left: 0;
            color: #00D084; /* green */
        }
        /* Avatar selection grid */
        .avatar-grid {
            display: grid;
            grid-template-columns: repeat(5, 1fr);
            gap: 10px;
            margin: 15px 0;
        }
        .avatar-option {
            font-size: 2rem;
            text-align: center;
            cursor: pointer;
            border: 2px solid transparent;
            border-radius: 10px;
            padding: 5px;
            transition: border 0.2s;
        }
        .avatar-option.selected {
            border-color: #00D084; /* green */
            background: #2a2a2a;
        }
        /* Floating chat button */
        .chat-float-btn {
            position: fixed;
            bottom: 20px;
            right: 20px;
            width: 60px;
            height: 60px;
            border-radius: 50%;
            background: #ff5e7d; /* pink */
            color: white;
            display: flex;
            align-items: center;
            justify-content: center;
            font-size: 30px;
            cursor: pointer;
            box-shadow: 0 4px 10px rgba(0,0,0,0.3);
            z-index: 999;
            border: 2px solid #fff;
        }
        .chat-float-btn:hover {
            transform: scale(1.05);
        }
        /* Welcome message bubble near chat button */
        .welcome-message {
            position: fixed;
            bottom: 90px;
            right: 20px;
            background: #1a1a1a;
            border: 1px solid #ff5e7d;
            border-radius: 20px;
            padding: 10px 15px;
            color: white;
            max-width: 250px;
            box-shadow: 0 4px 10px rgba(0,0,0,0.5);
            z-index: 1000;
            display: flex;
            align-items: center;
            gap: 8px;
            animation: fadeIn 0.3s;
        }
        .welcome-message .close-msg {
            cursor: pointer;
            font-size: 18px;
            color: #aaa;
            margin-left: 5px;
        }
        .welcome-message .close-msg:hover {
            color: white;
        }
        .welcome-message.hidden {
            display: none;
        }
        @keyframes fadeIn {
            from { opacity: 0; transform: translateY(10px); }
            to { opacity: 1; transform: translateY(0); }
        }
        /* Chat modal */
        #chatModal .modal-content {
            max-width: 400px;
            width: 90%;
            height: 500px;
            display: flex;
            flex-direction: column;
            padding: 15px;
        }
        #chatMessages {
            flex: 1;
            overflow-y: auto;
            margin-bottom: 10px;
            padding: 10px;
            background: #2a2a2a;
            border-radius: 10px;
        }
        #chatInput {
            background: #2a2a2a;
            border: 1px solid #ff5e7d; /* pink */
            border-radius: 30px;
            color: white;
            padding: 8px 12px;
            flex: 1;
        }
        #sendChat {
            background: #ff5e7d; /* pink */
            border: none;
            border-radius: 30px;
            color: white;
            padding: 8px 16px;
            margin-left: 8px;
            cursor: pointer;
        }
        .chat-input-row {
            display: flex;
            align-items: center;
        }
        /* Account section in drawer */
        .account-info {
            background: #2a2a2a;
            border-radius: 20px;
            padding: 15px;
            margin-bottom: 20px;
            border: 1px solid #1a1a1a; /* changed from pink to dark */
        }
        .account-info p {
            margin: 5px 0;
            display: flex;
            justify-content: space-between;
        }
        .account-info .label {
            color: #94a3b8;
        }
        .account-info .value {
            color: #00D084; /* green */
            font-weight: bold;
        }
        .edit-profile-btn {
            background: #00D084; /* green */
            color: black;
            border: none;
            border-radius: 40px;
            padding: 8px 0;
            width: 100%;
            margin-top: 10px;
            font-weight: bold;
            cursor: pointer;
        }
        /* Logo colors: bit red, pesa white */
        .logo-bit {
            color: #ff3b3b !important;
        }
        .logo-pesa {
            color: white !important;
        }
        #bettingTimer {
            position: absolute;
            bottom: 10px;
            left: 50%;
            transform: translateX(-50%);
            color: white;
            background: rgba(0,0,0,0.7);
            padding: 5px 15px;
            border-radius: 20px;
            z-index: 50;
            font-weight: bold;
        }
    </style>
</head>
<body>
    <!-- Matrix Rain Background -->
    <canvas id="matrixCanvas"></canvas>

    <!-- Toast container -->
    <div id="toast-container"></div>

    <!-- Wallet Info Modal -->
    <div id="walletModal" class="modal">
        <div class="modal-content">
            <span class="modal-close" id="closeWalletModal">&times;</span>
            <div style="display: flex; align-items: center; gap: 10px; margin-bottom: 20px;">
                <span style="font-size: 2rem;">👛</span>
                <h2 style="font-size: 1.5rem;">Wallet</h2>
            </div>
            <div class="wallet-row">
                <span>Balance</span>
                <span class="wallet-balance" id="walletBalance">KES 0.00</span>
            </div>
            <div class="wallet-buttons">
                <div class="wallet-btn" id="depositFromWallet">Deposit</div>
                <div class="wallet-btn outline" onclick="window.location.href='/withdraw'">Withdraw</div>
            </div>
            <div class="wallet-row">
                <span>Bonus</span>
                <span style="color: #00D084;">KES 20.00</span>
            </div>
            <div class="wallet-row">
                <span>Enter amount</span>
                <span style="color: white;">—</span>
            </div>
            <div style="background: #2a2a2a; padding: 10px; border-radius: 20px; margin: 15px 0;">
                <div class="wallet-row" style="border: none;">
                    <span>Minimum amount:</span><span>110/-</span>
                </div>
                <div class="wallet-row" style="border: none;">
                    <span>Maximum amount:</span><span>250,000/-</span>
                </div>
                <div class="wallet-row" style="border: none;">
                    <span>Daily transaction limit:</span><span>300,000/-</span>
                </div>
            </div>
            <div class="tax-note">
                <strong>Withholding tax:</strong> As provided for by the Income Tax Act, Cap 472, all gaming companies are required to withhold winnings at a rate of 20%. This is the Withholding Tax. In compliance with the law, we will deduct and remit to KRA 20% of all winnings.
            </div>
        </div>
    </div>

    <!-- Deposit Instructions Modal (NEW) -->
    <div id="depositModal" class="modal">
        <div class="modal-content">
            <span class="modal-close" id="closeDepositModal">&times;</span>
            <div style="display: flex; align-items: center; gap: 10px; margin-bottom: 15px;">
                <span style="font-size: 2rem;">💰</span>
                <h2 style="font-size: 1.5rem;">How to Deposit</h2>
            </div>
            <div class="deposit-instructions">
                <p><strong>Hey welcome to bitpesa aviator betting platform! 🎉</strong></p>
                <p><strong>Minimum deposit: 500 KES</strong></p>
                <h3>1. Depositing Using Safaricom (M‑Pesa)</h3>
                <ul>
                    <li>Open the M‑Pesa menu on your phone.</li>
                    <li>Select <strong>Lipa na M‑Pesa</strong>.</li>
                    <li>Choose <strong>Pay Bill</strong>.</li>
                    <li>Enter the Business Number (Paybill) configured for this deployment: <strong>{{ config.MPESA_PAYBILL or 'Not configured' }}</strong></li>
                    <li>Enter the account identifier provided by your deployment: <strong>{{ user.nickname if user else 'Not configured' }}</strong>.</li>
                    <li>Enter the Amount you want to deposit (minimum 500 KES).</li>
                    <li>Enter your M‑Pesa PIN.</li>
                    <li>Confirm the details and press OK.</li>
                    <li>You will receive a confirmation SMS from M‑Pesa.</li>
                    <li>The funds will automatically reflect in your Aviator wallet balance.</li>
                </ul>
                <h3>2. Depositing Using Airtel Money</h3>
                <ul>
                    <li>Dial <strong>*334#</strong> or open the Airtel Money menu.</li>
                    <li>Select <strong>Make Payments</strong>.</li>
                    <li>Choose <strong>Pay Bill / Business Number</strong>.</li>
                    <li>Enter the Paybill number configured for this deployment: <strong>{{ config.AIRTEL_PAYBILL or 'Not configured' }}</strong></li>
                    <li>Enter the account identifier provided by your deployment: <strong>{{ user.nickname if user else 'Not configured' }}</strong>.</li>
                    <li>Enter the amount to deposit (minimum 500 KES).</li>
                    <li>Enter your Airtel Money PIN.</li>
                    <li>Confirm the transaction.</li>
                    <li>You will receive an Airtel Money confirmation SMS.</li>
                    <li>The deposit will reflect in your Aviator account balance.</li>
                </ul>
            </div>
        </div>
    </div>

    <!-- Jackpot Leaderboard Modal -->
    <div id="jackpotModal" class="modal">
        <div class="modal-content">
            <span class="modal-close" id="closeJackpotModal">&times;</span>
            <h2 style="font-size: 2rem; color: #f8b83e;">KES 10,000</h2>
            <h3 style="font-size: 1.2rem; margin-bottom: 5px;">Crasher of the Hour Jackpot</h3>
            <p style="color: #aaa; margin-bottom: 10px;">Win by getting the highest cashout every hour</p>
            <p style="font-size: 0.9rem; background: #2a2a2a; padding: 4px 10px; border-radius: 20px; display: inline-block;">Minimum bet of KES 100 is required</p>

            <h4 style="margin: 20px 0 10px;">Leaderboard</h4>
            <table class="leaderboard-table">
                <tr><td class="rank">🟦</td><td class="player">A***S</td><td class="cashout">19.74x</td></tr>
                <tr><td class="rank">⚽</td><td class="player">T***O</td><td class="cashout">18.26x</td></tr>
                <tr><td class="rank">🔥</td><td class="player">S***h</td><td class="cashout">14.12x</td></tr>
                <tr><td class="rank">4</td><td class="player">M***a</td><td class="cashout">12.97x</td></tr>
                <tr><td class="rank">5</td><td class="player">C***s</td><td class="cashout">11.78x</td></tr>
                <tr><td class="rank">6</td><td class="player">D***k</td><td class="cashout">11.68x</td></tr>
                <tr><td class="rank">7</td><td class="player">N***o</td><td class="cashout">11.62x</td></tr>
                <tr><td class="rank">8</td><td class="player">K***e</td><td class="cashout">9.90x</td></tr>
                <tr><td class="rank">9</td><td class="player">M***j</td><td class="cashout">8.86x</td></tr>
                <tr><td class="rank">10</td><td class="player">N***a</td><td class="cashout">8.45x</td></tr>
            </table>

            <div class="winner-highlight">
                <strong>Winner:</strong> A***S · 19.74x
            </div>
        </div>
    </div>

    <!-- Chat Modal -->
    <div id="chatModal" class="modal">
        <div class="modal-content" style="height: 500px; display: flex; flex-direction: column;">
            <span class="modal-close" id="closeChatModal">&times;</span>
            <h3 style="margin-bottom: 10px;">Chat</h3>
            <div id="chatMessages" class="flex-1 overflow-y-auto mb-2 space-y-2"></div>
            <div class="chat-input-row">
                <input type="text" id="chatInput" placeholder="Type message..." class="flex-1 p-2 rounded">
                <button id="sendChat" class="px-4 py-2 rounded">Send</button>
            </div>
        </div>
    </div>

    <!-- Floating Chat Button and Welcome Message -->
    <div class="chat-float-btn" id="chatFloatBtn">🤖</div>
    <div id="welcomeMessage" class="welcome-message">
        <span>Hello {{ user.nickname }}, welcome to bitpesa!</span>
        <span class="close-msg" id="closeWelcomeMsg">&times;</span>
    </div>

    <!-- Top Header -->
    <div class="top-header">
        <button class="sound-btn" id="soundToggle">🔊 Sound</button>
        <button class="sound-btn" id="musicToggle">🎵 Music</button>
        <button class="sound-btn" id="animToggle">🎬 Animation</button>
        <span id="balanceDisplayTop" class="font-bold text-lg">KES {{ user.balance }}</span>
        <button id="logoutBtn" class="bg-red-600 px-3 py-1 rounded-lg text-sm hover:bg-red-700">Logout</button>
        <button id="walletPopupBtn" class="text-red-500 text-2xl font-bold">+</button>
        <button id="menuBtn" class="text-2xl">☰</button>
    </div>

    <!-- Main Content -->
    <div class="main-layout">
        <!-- Left Panel (Live Feed + Round History) -->
        <div class="panel-card rounded-lg p-3">
            <div class="top-logo">
                <div class="text-3xl font-bold">
                    <span class="logo-bit">bit</span><span class="logo-pesa">pesa</span>
                </div>
            </div>
            <div class="flex gap-2 mb-3 flex-wrap">
                <span class="tab active" id="tabAllBets">All Bets</span>
                <span class="tab" id="tabMyBets">MyBets</span>
                <span class="tab" id="tabTop">Top</span>
            </div>
            <div class="mb-3">
                <h3 class="text-sm font-semibold text-[#94a3b8] mb-2">RECENT WITHDRAWALS</h3>
                <div class="multiplier-row" id="multiplierHistory">
                    <!-- dynamic -->
                </div>
                <div class="mt-2 text-sm text-[#94a3b8]">Previous hand <span id="prevHand" class="text-white font-bold">0</span></div>
            </div>

            <!-- Round History from server with compress/expand -->
            <div class="mb-3">
                <div class="flex justify-between items-center">
                    <h3 class="text-sm font-semibold text-[#94a3b8]">ROUND HISTORY</h3>
                    <button id="compressHistory" class="compress-btn">Compress</button>
                </div>
                <div id="historyContainer" class="overflow-x-auto mt-2">
                    <!-- Table will be populated by JS from server -->
                </div>
            </div>

            <div>
                <table class="bet-table">
                    <thead>
                        <tr><th>User</th><th>Bet KES</th><th>X</th><th>Cash out KES</th></tr>
                    </thead>
                    <tbody id="betList">
                        <!-- live bets + fake withdrawals will be inserted here -->
                    </tbody>
                </table>
            </div>
        </div>

        <!-- Center Panel (Game) -->
        <div>
            <!-- Jackpot row -->
            <div class="jackpot-bar mb-2 jackpot-clickable" id="jackpotBtn">
                <div class="jackpot-icon">💰 JACKPOT</div>
                <div class="jackpot-text">KES 10,000 <span>Crasher of the Hour</span></div>
            </div>
            <!-- History strip -->
            <div class="history-strip mb-2" id="historyStrip"></div>

            <div class="game-container">
                <div class="game-area" id="gameArea">
                    <div class="graph-container" id="graphContainer">
                        <canvas id="graphCanvas"></canvas>
                        <div class="plane-icon" id="planeIcon">
                            <img src="{{ url_for('static', filename='ap3.png') }}" alt="plane">
                        </div>
                        <div class="multiplier-big" id="multiplierDisplay"></div>
                        <!-- Countdown timer element -->
                        <div id="bettingTimer"></div>
                    </div>

                    <div class="axis-dots" id="axisDots"></div>

                    <div class="radar-icon" id="radarIcon">
                        <img src="{{ url_for('static', filename='dfd1.png') }}" alt="radar">
                    </div>
                    <div class="waiting-text" id="waitingText">WAITING FOR NEXT ROUND</div>
                    <div class="waiting-progress-container" id="waitingProgressContainer">
                        <div class="waiting-progress" id="waitingProgress"></div>
                    </div>
                    <div class="flew-away" id="flewAway">
                        FLEW AWAY!
                        <span class="crash-multiplier" id="flewMultiplier">0.00x</span>
                    </div>
                </div>

                <div class="betting-row">
                    <!-- BET CARD (Left) -->
                    <div class="bet-card">
                        <div class="bet-controls">
                            <div class="bet-header">
                                <h2>BET</h2>
                                <div class="badge">LEFT</div>
                            </div>
                            <div class="auto-toggle">
                                <span>Auto Cashout</span>
                                <label class="toggle-switch">
                                    <input type="checkbox" id="leftAutoToggle" checked>
                                    <span class="slider"></span>
                                </label>
                            </div>
                            <div class="auto-toggle">
                                <span>Auto Bet</span>
                                <label class="toggle-switch">
                                    <input type="checkbox" id="leftAutoBetToggle">
                                    <span class="slider"></span>
                                </label>
                            </div>
                            <div class="first-row" id="leftAmountRow">
                                <div class="btn-special" id="leftAmountMinus">-</div>
                                <div class="btn-special" id="leftAmountDisplay">10.00 KES</div>
                                <div class="btn-special" id="leftAmountPlus">+</div>
                            </div>
                            <div class="first-row mt-2" id="leftMultiplierRow">
                                <div class="btn-special" id="leftMultiplierMinus">-</div>
                                <div class="btn-special" id="leftMultiplierDisplay">2.0x</div>
                                <div class="btn-special" id="leftMultiplierPlus">+</div>
                            </div>
                            <div class="chips">
                                <div class="chip" data-left="10">10</div>
                                <div class="chip" data-left="100">100</div>
                                <div class="chip" data-left="3000">3000</div>
                                <div class="chip amount-chip" id="leftAmountChip">10.00 KES</div>
                            </div>
                        </div>
                        <div class="bet-button-wrapper">
                            <button class="bet-button" id="leftActionBtn">BET</button>
                        </div>
                    </div>

                    <!-- AUTO CARD (Right) -->
                    <div class="bet-card">
                        <div class="bet-controls">
                            <div class="bet-header">
                                <h2>AUTO</h2>
                                <div class="badge">RIGHT</div>
                            </div>
                            <div class="auto-toggle">
                                <span>Auto Cashout</span>
                                <label class="toggle-switch">
                                    <input type="checkbox" id="rightAutoToggle" checked>
                                    <span class="slider"></span>
                                </label>
                            </div>
                            <div class="first-row" id="rightAmountRow">
                                <div class="btn-special" id="rightAmountMinus">-</div>
                                <div class="btn-special" id="rightAmountDisplay">10.00 KES</div>
                                <div class="btn-special" id="rightAmountPlus">+</div>
                            </div>
                            <div class="first-row mt-2" id="rightMultiplierRow">
                                <div class="btn-special" id="rightMultiplierMinus">-</div>
                                <div class="btn-special" id="rightMultiplierDisplay">2.0x</div>
                                <div class="btn-special" id="rightMultiplierPlus">+</div>
                            </div>
                            <div class="chips">
                                <div class="chip" data-right="100">100</div>
                                <div class="chip" data-right="500">500</div>
                                <div class="chip" data-right="1000">1000</div>
                                <div class="chip" data-right="3000">3000</div>
                                <div class="chip amount-chip" id="rightAmountChip">10.00 KES</div>
                            </div>
                        </div>
                        <div class="bet-button-wrapper">
                            <button class="bet-button" id="rightActionBtn">BET</button>
                        </div>
                    </div>
                </div>

                <!-- Balance below right card -->
                <div class="balance-footer">
                    <div class="balance-box">BALANCE <span id="balanceDisplay">10000.00</span> KES</div>
                </div>
                <!-- Provably Fair message -->
                <div class="game-footer">
                    <span class="check-icon">✅</span> This game is <strong>Provably Fair</strong> — Powered by Spribe
                </div>
            </div>
        </div>
    </div>

    <!-- Drawer Menu -->
    <div id="drawer" class="drawer">
        <button id="closeDrawer" class="text-white text-2xl absolute top-4 right-4">&times;</button>
        <div class="mt-8">
            <div class="account-info">
                <p><span class="label">Nickname:</span> <span class="value">{{ user.nickname }}</span></p>
                <p><span class="label">Phone:</span> <span class="value">{{ user.phone }}</span></p>
                <p><span class="label">Balance:</span> <span class="value">KES {{ user.balance }}</span></p>
                <p><span class="label">Referral Code:</span> <span class="value">{{ user.referral_code }}</span></p>
                <button class="edit-profile-btn" onclick="window.location.href='/account'">Edit Profile</button>
            </div>
            <a href="#" onclick="openDepositModal(); return false;">Deposit</a>
            <a href="/account">Account</a>
            <a href="/game-rules">Game Rules</a>
            <a href="/game-limits">Game Limits</a>
            <a href="/how-to-play">How to Play</a>
            <a href="/refer-earn">Refer and Earn</a>
            <a href="/faq">FAQ</a>
            {% if user.is_admin %}<a href="/admin">Admin Panel</a>{% endif %}
        </div>
    </div>

    <script>
        // Matrix rain background (unchanged)
        const canvas = document.getElementById('matrixCanvas');
        const ctx = canvas.getContext('2d');
        let width, height;
        function resizeCanvas() {
            width = window.innerWidth;
            height = window.innerHeight;
            canvas.width = width;
            canvas.height = height;
        }
        window.addEventListener('resize', resizeCanvas);
        resizeCanvas();

        const letters = "01アイウエオカキクケコサシスセソタチツテトナニヌネノハヒフヘホマミムメモヤユヨラリルレロワヲン";
        const fontSize = 14;
        const columns = Math.floor(width / fontSize);
        const drops = new Array(columns).fill(1);

        function drawMatrix() {
            ctx.fillStyle = 'rgba(15, 23, 42, 0.05)';
            ctx.fillRect(0, 0, width, height);
            ctx.font = fontSize + 'px monospace';
            for (let i = 0; i < drops.length; i++) {
                const text = letters[Math.floor(Math.random() * letters.length)];
                const x = i * fontSize;
                const y = drops[i] * fontSize;
                const hue = (Math.random() * 360) | 0;
                ctx.fillStyle = `hsl(${hue}, 100%, 60%)`;
                ctx.fillText(text, x, y);
                if (y > height && Math.random() > 0.975) {
                    drops[i] = 0;
                }
                drops[i]++;
            }
        }
        setInterval(drawMatrix, 50);

        // Phase management variables
        let gamePhase = 'waiting';          // 'betting', 'flying', 'crashed'
        let bettingCountdown = 10;
        let countdownInterval = null;

        // Current user data
        const currentUserAvatar = '{{ user.avatar|default('👤') }}';
        const currentUserNickname = {{ user.nickname|tojson }};
        const currentUserId = {{ user.id|tojson }};
        const isAdmin = {{ user.is_admin|tojson|default(false) }};

        // Function to format user name with avatars
        function formatUserName(userStr, avatar) {
            if (avatar) {
                return `<span class="avatar-container" style="background: #4a5568;">${avatar}</span>${userStr}`;
            }
            const cleanName = userStr.replace(/[\\u{1F300}-\\u{1F6FF}]/u, '').trim();
            let hash = 0;
            for (let i = 0; i < cleanName.length; i++) {
                hash = ((hash << 5) - hash) + cleanName.charCodeAt(i);
                hash |= 0;
            }
            const isMale = Math.abs(hash) % 2 === 0;
            const icon = isMale ? '<i class="fas fa-male"></i>' : '<i class="fas fa-female"></i>';
            const colorClass = isMale ? 'avatar-container purple' : 'avatar-container magenta';
            return `<span class="${colorClass}">${icon}</span>${cleanName}`;
        }

        function openDepositModal() {
            document.getElementById('depositModal').style.display = 'flex';
        }

        // Welcome message close
        const welcomeMsg = document.getElementById('welcomeMessage');
        const closeWelcome = document.getElementById('closeWelcomeMsg');
        closeWelcome.addEventListener('click', () => {
            welcomeMsg.classList.add('hidden');
            localStorage.setItem('welcomeDismissed', 'true');
        });
        if (localStorage.getItem('welcomeDismissed') === 'true') {
            welcomeMsg.classList.add('hidden');
        }

        // Fetch round history
        let historyData = [];
        async function fetchRoundHistory() {
            const res = await fetch('/api/rounds/history?limit=50');
            const rounds = await res.json();
            const rows = [];
            let currentRow = [];
            rounds.forEach((r, idx) => {
                currentRow.push(r.crash);
                if (currentRow.length === 15 || idx === rounds.length-1) {
                    rows.push(currentRow.slice());
                    currentRow = [];
                }
            });
            historyData = rows;
            renderHistory();
        }

        let historyExpanded = true;
        function renderHistory() {
            const container = document.getElementById('historyContainer');
            let html = '<table class="history-table">';
            if (historyExpanded) {
                historyData.forEach(row => {
                    html += '<tr>';
                    row.forEach(val => {
                        html += `<td>${val.toFixed(2)}x</td>`;
                    });
                    html += '</tr>';
                });
            } else {
                const lastRow = historyData.length ? historyData[historyData.length-1] : [];
                html += '<tr>';
                lastRow.forEach(val => {
                    html += `<td>${val.toFixed(2)}x</td>`;
                });
                html += '</tr>';
            }
            html += '</table>';
            container.innerHTML = html;
        }

        document.getElementById('compressHistory').addEventListener('click', function() {
            historyExpanded = !historyExpanded;
            this.textContent = historyExpanded ? 'Compress' : 'Expand';
            renderHistory();
        });

        // Socket and UI globals
        const socket = io();
        let currentMultiplier = 1.00;
        let crashPoint = 1.00;
        let gameActive = false;
        let myBets = [];
        let myLeftBetId = null;
        let myRightBetId = null;
        let leftAutoBetEnabled = false;
        let rightAutoBetEnabled = false;

        const csrfToken = document.querySelector('meta[name="csrf-token"]').getAttribute('content');
        const balanceDisplay = document.getElementById('balanceDisplayTop');
        const betList = document.getElementById('betList');
        const chatMessages = document.getElementById('chatMessages');
        const chatInput = document.getElementById('chatInput');
        const sendChat = document.getElementById('sendChat');
        const menuBtn = document.getElementById('menuBtn');
        const drawer = document.getElementById('drawer');
        const closeDrawer = document.getElementById('closeDrawer');
        const tabAll = document.getElementById('tabAllBets');
        const tabMy = document.getElementById('tabMyBets');
        const tabTop = document.getElementById('tabTop');
        const prevHandSpan = document.getElementById('prevHand');
        const logoutBtn = document.getElementById('logoutBtn');
        const fakeUsers = {{ FAKE_USERS|tojson }};

        // Chat modal
        const chatModal = document.getElementById('chatModal');
        const chatFloatBtn = document.getElementById('chatFloatBtn');
        const closeChatModal = document.getElementById('closeChatModal');

        chatFloatBtn.addEventListener('click', () => {
            chatModal.style.display = 'flex';
        });
        closeChatModal.addEventListener('click', () => {
            chatModal.style.display = 'none';
        });
        window.addEventListener('click', (e) => {
            if (e.target === chatModal) chatModal.style.display = 'none';
        });

        // Balance updates
        const balanceFooter = document.getElementById('balanceDisplay');
        function updateBalanceFromServer() {
            fetch('/api/balance').then(res => res.json()).then(data => {
                balanceDisplay.textContent = 'KES ' + data.balance.toFixed(2);
                if (balanceFooter) balanceFooter.textContent = data.balance.toFixed(2);
                document.getElementById('walletBalance').textContent = 'KES ' + data.balance.toFixed(2);
                const drawerBalance = document.querySelector('.account-info .value:nth-child(2)');
                if (drawerBalance) drawerBalance.textContent = 'KES ' + data.balance.toFixed(2);
            });
        }

        function showToast(message, type = 'error') {
            const container = document.getElementById('toast-container');
            const toast = document.createElement('div');
            toast.className = 'toast';
            toast.textContent = message;
            container.appendChild(toast);
            setTimeout(() => toast.remove(), 5000);
        }

        function setButtonLoading(button, isLoading) {
            const spinner = button.querySelector('.spinner-small');
            if (isLoading) {
                button.disabled = true;
                if (!spinner) {
                    const newSpinner = document.createElement('span');
                    newSpinner.className = 'spinner-small';
                    button.appendChild(newSpinner);
                }
            } else {
                button.disabled = false;
                if (spinner) spinner.remove();
            }
        }

        // Audio (keep original sound functions)
        let audioCtx = null;
        let engineOsc = null;
        let engineGain = null;
        let crashBuffer = null;
        let soundEnabled = true;

        function initAudio() {
            if (audioCtx) return;
            audioCtx = new (window.AudioContext || window.webkitAudioContext)();
            const crashDur = 0.3;
            const sampleRate = audioCtx.sampleRate;
            const buffer = audioCtx.createBuffer(1, sampleRate * crashDur, sampleRate);
            const data = buffer.getChannelData(0);
            for (let i = 0; i < buffer.length; i++) {
                data[i] = Math.random() * 2 - 1;
                const env = Math.exp(-i / (sampleRate * 0.1));
                data[i] *= env;
            }
            crashBuffer = buffer;
        }

        function startEngineSound() {
            if (!soundEnabled || !audioCtx) return;
            if (engineOsc) engineOsc.stop();
            engineOsc = audioCtx.createOscillator();
            engineGain = audioCtx.createGain();
            engineOsc.type = 'sawtooth';
            engineOsc.frequency.setValueAtTime(80, audioCtx.currentTime);
            engineGain.gain.setValueAtTime(0.1, audioCtx.currentTime);
            engineOsc.connect(engineGain);
            engineGain.connect(audioCtx.destination);
            engineOsc.start();
        }

        function updateEngineSound(multiplier) {
            if (!soundEnabled || !audioCtx || !engineOsc) return;
            const freq = 80 + multiplier * 20;
            engineOsc.frequency.setValueAtTime(freq, audioCtx.currentTime);
        }

        function stopEngineSound() {
            if (engineOsc) {
                engineOsc.stop();
                engineOsc = null;
            }
        }

        function playCrashSound() {
            if (!soundEnabled || !audioCtx || !crashBuffer) return;
            const source = audioCtx.createBufferSource();
            source.buffer = crashBuffer;
            source.connect(audioCtx.destination);
            source.start();
        }

        document.getElementById('soundToggle').addEventListener('click', () => {
            soundEnabled = !soundEnabled;
            if (!soundEnabled) stopEngineSound();
            else if (gameActive) startEngineSound();
            showToast('Sound ' + (soundEnabled ? 'ON' : 'OFF'), 'info');
        });

        function initAudioOnFirstClick() {
            initAudio();
            document.removeEventListener('click', initAudioOnFirstClick);
        }
        document.addEventListener('click', initAudioOnFirstClick);

        // Socket event handlers – PHASE MANAGEMENT
        socket.on('phase_change', (data) => {
            gamePhase = data.phase;
            if (gamePhase === 'betting') {
                // Hide waiting overlay, show betting UI
                waitingText.style.display = 'none';
                waitingProgressContainer.style.display = 'none';
                radar.style.display = 'none';
                plane.style.display = 'block';
                plane.style.transform = 'rotate(0deg)';
                if (data.countdown) {
                    bettingCountdown = data.countdown;
                    updateBettingCountdown();
                }
                // Enable bet buttons (remove waiting class)
                leftActionBtn.classList.remove('waiting');
                rightActionBtn.classList.remove('waiting');
                leftActionBtn.innerHTML = 'BET';
                rightActionBtn.innerHTML = 'BET';
            }
            else if (gamePhase === 'flying') {
                // The round_start event will trigger animation; we just ensure UI is ready
                // Buttons will be updated by the animation loop's cashout logic
            }
            else if (gamePhase === 'crashed') {
                // Show waiting overlay
                waitingText.style.display = 'block';
                waitingProgressContainer.style.display = 'block';
                radar.style.display = 'block';
                plane.style.display = 'none';
                // Disable buttons
                leftActionBtn.classList.add('waiting');
                rightActionBtn.classList.add('waiting');
                leftActionBtn.innerHTML = 'WAIT';
                rightActionBtn.innerHTML = 'WAIT';
                // Clear any countdown interval
                if (countdownInterval) clearInterval(countdownInterval);
                const timerEl = document.getElementById('bettingTimer');
                if (timerEl) timerEl.style.display = 'none';
            }
        });

        socket.on('countdown', (data) => {
            if (data.phase === 'betting') {
                bettingCountdown = data.seconds;
                updateBettingCountdown();
            }
        });

        function updateBettingCountdown() {
            let timerEl = document.getElementById('bettingTimer');
            if (!timerEl) {
                timerEl = document.createElement('div');
                timerEl.id = 'bettingTimer';
                document.getElementById('graphContainer').appendChild(timerEl);
            }
            timerEl.textContent = `Takeoff in ${bettingCountdown}s`;
            timerEl.style.display = 'block';
            if (bettingCountdown <= 0) {
                timerEl.style.display = 'none';
            }
        }

        socket.on('round_start', (data) => {
            crashPoint = data.crash;
            currentMultiplier = 1.00;
            gameActive = true;
            // The phase_change already set gamePhase to 'flying', but we ensure here
            startRound();   // defined in animation script
            if (soundEnabled) {
                initAudio();
                startEngineSound();
            }
            // Auto bet: if enabled, place bet automatically
            if (leftAutoBetEnabled && !myLeftBetId) {
                placeLeftBet();
            }
            if (rightAutoBetEnabled && !myRightBetId) {
                placeRightBet();
            }
        });

        socket.on('multiplier', (data) => {
            currentMultiplier = data.multiplier;
            updateEngineSound(currentMultiplier);
            if (gameActive && currentMultiplier >= crashPoint) {
                gameActive = false;
                stopEngineSound();
                playCrashSound();
            }
        });

        socket.on('round_end', (data) => {
            gameActive = false;
            prevHandSpan.textContent = data.crash.toFixed(2);
            updateMultiplierHistory(data.history);
            console.log('Server seed revealed:', data.server_seed);
            stopEngineSound();
            fetchRoundHistory();
            // UI changes handled by phase_change
        });

        socket.on('new_bet', (data) => {
            addBetRow(data.user, data.amount, null, null, data.bet_id, data.user_id, data.avatar);
            if (data.user_id === currentUserId) {
                if (!myLeftBetId) {
                    myLeftBetId = data.bet_id;
                    leftActive = true;
                    leftCashed = false;
                } else if (!myRightBetId) {
                    myRightBetId = data.bet_id;
                    rightActive = true;
                    rightCashed = false;
                }
                refreshAviatorUI();
            }
        });

        socket.on('cashout', (data) => {
            updateBetRow(data.user, data.amount, data.multiplier);
            if (data.user_id === currentUserId) {
                if (data.bet_id === myLeftBetId) {
                    myLeftBetId = null;
                    leftActive = false;
                    leftCashed = true;
                } else if (data.bet_id === myRightBetId) {
                    myRightBetId = null;
                    rightActive = false;
                    rightCashed = true;
                }
                refreshAviatorUI();
            }
            updateBalanceFromServer();
        });

        socket.on('chat_message', (data) => {
            const div = document.createElement('div');
            div.className = 'text-sm';
            let userDisplay = data.user;
            if (data.avatar) {
                userDisplay = formatUserName(data.user, data.avatar);
            } else {
                userDisplay = formatUserName(data.user, null);
            }
            div.innerHTML = `<span class="text-blue-400">${userDisplay}:</span> <span class="text-gray-200">${data.message}</span>`;
            chatMessages.appendChild(div);
            chatMessages.scrollTop = chatMessages.scrollHeight;
        });

        socket.on('error', (data) => {
            showToast(data.message);
        });

        // Chat
        sendChat.addEventListener('click', () => {
            const msg = chatInput.value.trim();
            if (msg) {
                socket.emit('send_message', { message: msg });
                chatInput.value = '';
            }
        });
        chatInput.addEventListener('keypress', (e) => {
            if (e.key === 'Enter') sendChat.click();
        });

        // Drawer
        menuBtn.addEventListener('click', () => drawer.classList.add('open'));
        closeDrawer.addEventListener('click', () => drawer.classList.remove('open'));

        // Logout
        logoutBtn.addEventListener('click', () => {
            fetch('/api/logout', { method: 'POST', headers: { 'X-CSRFToken': csrfToken } })
                .then(() => window.location.href = '/login');
        });

        // Tabs
        tabAll.addEventListener('click', () => { setActiveTab('all'); loadAllBets(); });
        tabMy.addEventListener('click', () => { setActiveTab('my'); loadMyBets(); });
        tabTop.addEventListener('click', () => { setActiveTab('top'); loadTopWinners(); });

        function setActiveTab(tab) {
            [tabAll, tabMy, tabTop].forEach(t => t.classList.remove('active'));
            if (tab === 'all') tabAll.classList.add('active');
            else if (tab === 'my') tabMy.classList.add('active');
            else if (tab === 'top') tabTop.classList.add('active');
        }

        function loadAllBets() { /* keep live feed */ }
        function loadMyBets() {
            fetch('/api/bets/history').then(res => res.json()).then(bets => {
                betList.innerHTML = '';
                bets.forEach(b => {
                    let multiplier = b.cashed_out_at ? b.cashed_out_at : null;
                    addBetRow('You', b.amount, multiplier, b.payout, b.id, currentUserId, currentUserAvatar);
                });
            });
        }
        function loadTopWinners() {
            fetch('/api/top/winners').then(res => res.json()).then(winners => {
                betList.innerHTML = '';
                winners.forEach(w => addBetRow(w.user, '—', null, w.total, null, null, null));
            });
        }

        // Helper to update multiplier history strip with colors
        function updateMultiplierHistory(history) {
            const histDiv = document.getElementById('multiplierHistory');
            histDiv.innerHTML = '';
            history.forEach(mult => {
                const span = document.createElement('span');
                span.className = 'multiplier-item';
                span.textContent = mult.toFixed(2) + 'x';
                histDiv.appendChild(span);
            });
        }

        function colorizeDigits(number) {
            const numStr = number.toFixed(2);
            const digits = numStr.split('');
            const colors = ['#ff5e7d', '#9d65ff', '#00D084', '#f8b83e', '#5a8cff', '#ffa0c1'];
            return digits.map(d => {
                if (d === '.' || d === 'x') return d;
                const color = colors[Math.floor(Math.random() * colors.length)];
                return `<span style="color:${color};">${d}</span>`;
            }).join('');
        }

        function addBetRow(user, amount, multiplier, cashout, betId, userId, avatar) {
            const row = document.createElement('tr');
            row.className = 'bet-row';
            if (userId === currentUserId) row.classList.add('my-bet');
            let multiplierDisplay = multiplier ? multiplier.toFixed(2) + 'x' : '—';
            let cashoutDisplay = '—';
            if (cashout) {
                cashoutDisplay = `<span class="cashout-amount">KES ${cashout.toFixed(2)}</span>`;
            }
            const formattedUser = formatUserName(user, avatar);
            row.innerHTML = `<td>${formattedUser}</td><td>${typeof amount === 'number' ? 'KES ' + amount.toFixed(2) : amount}</td><td>${multiplierDisplay}</td><td class="${cashout ? 'cashout-highlight' : ''}">${cashoutDisplay}</td>`;
            betList.appendChild(row);
            if (betList.children.length > 15) betList.removeChild(betList.firstChild);
            if (userId === currentUserId && gameActive && !cashout) {
                row.addEventListener('click', () => {
                    socket.emit('cashout', { bet_id: betId });
                });
            }
        }

        function updateBetRow(user, amount, multiplier) {
            const rows = betList.children;
            for (let row of rows) {
                if (row.cells[0].textContent.includes(user) && row.cells[1].textContent.includes(amount.toFixed(2))) {
                    const cashoutAmount = (amount * multiplier).toFixed(2);
                    row.cells[2].textContent = multiplier.toFixed(2) + 'x';
                    row.cells[3].innerHTML = `<span class="cashout-amount">KES ${cashoutAmount}</span>`;
                    row.cells[3].className = 'cashout-highlight';
                    break;
                }
            }
        }

        // Fake live activity
        let fakeRowCount = 0;
        function addFakeCashout() {
            const user = fakeUsers[Math.floor(Math.random() * fakeUsers.length)];
            const betAmount = Math.floor(Math.random() * (3000 - 50 + 1)) + 50;
            const multiplier = (Math.random() * (10 - 1.1) + 1.1).toFixed(2);
            const payout = betAmount * multiplier;
            const row = document.createElement('tr');
            row.className = 'bet-row';
            row.setAttribute('data-fake', 'true');
            const formattedUser = formatUserName(user.name, null);
            row.innerHTML = `<td>${formattedUser}</td><td>KES ${betAmount.toFixed(2)}</td><td>${multiplier}x</td><td class="cashout-highlight">KES ${payout.toFixed(2)}</td>`;
            betList.appendChild(row);

            const fakeRows = document.querySelectorAll('#betList tr[data-fake="true"]');
            if (fakeRows.length > 6) {
                fakeRows[0].remove();
            }
        }
        setInterval(addFakeCashout, 5000);

        document.getElementById('musicToggle').addEventListener('click', () => showToast('Music toggled (demo)', 'info'));
        document.getElementById('animToggle').addEventListener('click', () => showToast('Animation toggled (demo)', 'info'));

        // Wallet modal
        const walletModal = document.getElementById('walletModal');
        const walletPopupBtn = document.getElementById('walletPopupBtn');
        const closeWalletModal = document.getElementById('closeWalletModal');
        const depositFromWallet = document.getElementById('depositFromWallet');
        const depositModal = document.getElementById('depositModal');
        const closeDepositModal = document.getElementById('closeDepositModal');

        walletPopupBtn.addEventListener('click', () => {
            updateBalanceFromServer();
            walletModal.style.display = 'flex';
        });
        closeWalletModal.addEventListener('click', () => walletModal.style.display = 'none');
        window.addEventListener('click', (e) => {
            if (e.target === walletModal) walletModal.style.display = 'none';
        });

        depositFromWallet.addEventListener('click', () => {
            walletModal.style.display = 'none';
            depositModal.style.display = 'flex';
        });
        closeDepositModal.addEventListener('click', () => depositModal.style.display = 'none');
        window.addEventListener('click', (e) => {
            if (e.target === depositModal) depositModal.style.display = 'none';
        });

        // Jackpot modal
        const jackpotModal = document.getElementById('jackpotModal');
        const jackpotBtn = document.getElementById('jackpotBtn');
        const closeJackpotModal = document.getElementById('closeJackpotModal');

        jackpotBtn.addEventListener('click', () => {
            jackpotModal.style.display = 'flex';
        });
        closeJackpotModal.addEventListener('click', () => jackpotModal.style.display = 'none');
        window.addEventListener('click', (e) => {
            if (e.target === jackpotModal) jackpotModal.style.display = 'none';
        });

        // ------------------------------------------------------------------
        // AVIATOR SCRIPT (adapted with minus/plus controls and auto toggle for both cards)
        // ------------------------------------------------------------------
        (function() {
            const PIXELS_PER_FRAME = 2.2;
            const Y_SCALE = 42;
            const RATE = 0.01;
            const PLANE_PIVOT_X = 12.5;
            const PLANE_PIVOT_Y = 75;
            const OSC_AMP = 0.08;
            const OSC_FREQ = 0.025;

            const gameArea = document.getElementById('gameArea');
            const graphContainer = document.getElementById('graphContainer');
            const canvas = document.getElementById('graphCanvas');
            const ctx = canvas.getContext('2d');
            const plane = document.getElementById('planeIcon');
            const radar = document.getElementById('radarIcon');
            const multiplierBig = document.getElementById('multiplierDisplay');
            const waitingText = document.getElementById('waitingText');
            const waitingProgressContainer = document.getElementById('waitingProgressContainer');
            const waitingProgress = document.getElementById('waitingProgress');
            const flewAwayDiv = document.getElementById('flewAway');
            const flewMultiplier = document.getElementById('flewMultiplier');
            const balanceSpan = document.getElementById('balanceDisplay');
            const historyStrip = document.getElementById('historyStrip');
            const axisDots = document.getElementById('axisDots');

            // Left card elements
            const leftAmountDisplay = document.getElementById('leftAmountDisplay');
            const leftAmountChip = document.getElementById('leftAmountChip');
            const leftActionBtn = document.getElementById('leftActionBtn');
            const leftAmountMinus = document.getElementById('leftAmountMinus');
            const leftAmountPlus = document.getElementById('leftAmountPlus');
            const leftMultiplierMinus = document.getElementById('leftMultiplierMinus');
            const leftMultiplierPlus = document.getElementById('leftMultiplierPlus');
            const leftMultiplierDisplay = document.getElementById('leftMultiplierDisplay');
            const leftAutoToggle = document.getElementById('leftAutoToggle');
            const leftAutoBetToggle = document.getElementById('leftAutoBetToggle');
            const leftMultiplierRow = document.getElementById('leftMultiplierRow');
            const leftChips = document.querySelectorAll('[data-left]');

            // Right card elements
            const rightAmountDisplay = document.getElementById('rightAmountDisplay');
            const rightAmountChip = document.getElementById('rightAmountChip');
            const rightMultiplierDisplay = document.getElementById('rightMultiplierDisplay');
            const rightActionBtn = document.getElementById('rightActionBtn');
            const rightAmountMinus = document.getElementById('rightAmountMinus');
            const rightAmountPlus = document.getElementById('rightAmountPlus');
            const rightMultiplierMinus = document.getElementById('rightMultiplierMinus');
            const rightMultiplierPlus = document.getElementById('rightMultiplierPlus');
            const rightChips = document.querySelectorAll('[data-right]');
            const rightAutoToggle = document.getElementById('rightAutoToggle');
            const rightMultiplierRow = document.getElementById('rightMultiplierRow');

            plane.style.transformOrigin = PLANE_PIVOT_X + 'px ' + PLANE_PIVOT_Y + 'px';

            // State
            window.leftBetAmount = 10;
            window.leftActive = false;
            window.leftCashed = false;
            window.leftAutoEnabled = true;
            window.leftAutoMultiplier = 2.0;
            leftAutoBetEnabled = false;

            window.rightBetAmount = 10;
            window.rightActive = false;
            window.rightCashed = false;
            window.rightAutoEnabled = true;
            window.rightAutoMultiplier = 2.0;
            rightAutoBetEnabled = false;

            let gameState = 'waiting';
            let multiplier = 1.0;
            let crashPoint = 0.0;
            let points = [];
            let animFrame;
            let historyMultipliers = [];
            let waitingInterval = null;
            let flyawaySpeed = 20;
            let lastAngle = 0;
            let lastPlaneX = 0, lastPlaneY = 1.0;
            let prevPlaneX = 0, prevPlaneY = 1.0;
            let currentScale = 1.0;
            let containerW = 0, containerH = 0;
            let stripeRotation = 0;
            const ROTATION_SPEED = 0.003;
            const NUM_WEDGES = 60;

            const pillColors = ['#ff5e7d', '#9d65ff', '#00D084', '#f8b83e', '#5a8cff', '#ffa0c1'];

            function colorizeDigits(number) {
                const numStr = number.toFixed(2);
                const digits = numStr.split('');
                const colors = ['#ff5e7d', '#9d65ff', '#00D084', '#f8b83e', '#5a8cff', '#ffa0c1'];
                return digits.map(d => {
                    if (d === '.' || d === 'x') return d;
                    const color = colors[Math.floor(Math.random() * colors.length)];
                    return `<span style="color:${color};">${d}</span>`;
                }).join('');
            }

            window.refreshAviatorUI = function() {
                balanceSpan.textContent = (parseFloat(balanceDisplay.textContent.replace('KES ','')) || 0).toFixed(2);
                leftAmountDisplay.textContent = leftBetAmount.toFixed(2) + ' KES';
                leftAmountChip.textContent = leftBetAmount.toFixed(2) + ' KES';
                leftMultiplierDisplay.textContent = leftAutoMultiplier.toFixed(1) + 'x';
                rightAmountDisplay.textContent = rightBetAmount.toFixed(2) + ' KES';
                rightAmountChip.textContent = rightBetAmount.toFixed(2) + ' KES';
                rightMultiplierDisplay.textContent = rightAutoMultiplier.toFixed(1) + 'x';

                if (leftActive && !leftCashed && gameState === 'playing') {
                    leftActionBtn.innerHTML = `CASHOUT <span class="multiplier-digit">${colorizeDigits(multiplier)}x</span>`;
                    leftActionBtn.classList.add('cashout-mode');
                } else {
                    leftActionBtn.innerHTML = 'BET';
                    leftActionBtn.classList.remove('cashout-mode');
                }
                if (rightActive && !rightCashed && gameState === 'playing') {
                    rightActionBtn.innerHTML = `CASHOUT <span class="multiplier-digit">${colorizeDigits(multiplier)}x</span>`;
                    rightActionBtn.classList.add('cashout-mode');
                } else {
                    rightActionBtn.innerHTML = 'BET';
                    rightActionBtn.classList.remove('cashout-mode');
                }
            };

            leftAmountMinus.addEventListener('click', () => {
                if (gamePhase !== 'playing' && !leftActive) {
                    leftBetAmount = Math.max(10, leftBetAmount - 10);
                    refreshAviatorUI();
                }
            });
            leftAmountPlus.addEventListener('click', () => {
                if (gamePhase !== 'playing' && !leftActive) {
                    leftBetAmount += 10;
                    refreshAviatorUI();
                }
            });
            leftMultiplierMinus.addEventListener('click', () => {
                if (gamePhase !== 'playing' && !leftActive && leftAutoEnabled) {
                    leftAutoMultiplier = Math.max(1.0, leftAutoMultiplier - 0.1);
                    leftAutoMultiplier = Math.round(leftAutoMultiplier * 10) / 10;
                    refreshAviatorUI();
                }
            });
            leftMultiplierPlus.addEventListener('click', () => {
                if (gamePhase !== 'playing' && !leftActive && leftAutoEnabled) {
                    leftAutoMultiplier = Math.min(10.0, leftAutoMultiplier + 0.1);
                    leftAutoMultiplier = Math.round(leftAutoMultiplier * 10) / 10;
                    refreshAviatorUI();
                }
            });
            leftChips.forEach(chip => chip.addEventListener('click', (e) => {
                if (gamePhase !== 'playing' && !leftActive) {
                    leftBetAmount = parseInt(e.target.dataset.left, 10);
                    refreshAviatorUI();
                }
            }));
            leftAutoToggle.addEventListener('change', (e) => {
                leftAutoEnabled = e.target.checked;
                if (leftAutoEnabled) {
                    leftMultiplierRow.classList.remove('disabled-row');
                } else {
                    leftMultiplierRow.classList.add('disabled-row');
                }
            });
            leftAutoBetToggle.addEventListener('change', (e) => {
                leftAutoBetEnabled = e.target.checked;
            });

            rightAmountMinus.addEventListener('click', () => {
                if (gamePhase !== 'playing' && !rightActive) {
                    rightBetAmount = Math.max(10, rightBetAmount - 10);
                    refreshAviatorUI();
                }
            });
            rightAmountPlus.addEventListener('click', () => {
                if (gamePhase !== 'playing' && !rightActive) {
                    rightBetAmount += 10;
                    refreshAviatorUI();
                }
            });
            rightMultiplierMinus.addEventListener('click', () => {
                if (gamePhase !== 'playing' && !rightActive && rightAutoEnabled) {
                    rightAutoMultiplier = Math.max(1.0, rightAutoMultiplier - 0.1);
                    rightAutoMultiplier = Math.round(rightAutoMultiplier * 10) / 10;
                    refreshAviatorUI();
                }
            });
            rightMultiplierPlus.addEventListener('click', () => {
                if (gamePhase !== 'playing' && !rightActive && rightAutoEnabled) {
                    rightAutoMultiplier = Math.min(10.0, rightAutoMultiplier + 0.1);
                    rightAutoMultiplier = Math.round(rightAutoMultiplier * 10) / 10;
                    refreshAviatorUI();
                }
            });
            rightChips.forEach(chip => chip.addEventListener('click', (e) => {
                if (gamePhase !== 'playing' && !rightActive) {
                    rightBetAmount = parseInt(e.target.dataset.right, 10);
                    refreshAviatorUI();
                }
            }));
            rightAutoToggle.addEventListener('change', (e) => {
                rightAutoEnabled = e.target.checked;
                if (rightAutoEnabled) {
                    rightMultiplierRow.classList.remove('disabled-row');
                } else {
                    rightMultiplierRow.classList.add('disabled-row');
                }
            });

            function drawZebraStripes(ctx, w, h) {
                if (!w || !h) return;
                const ox = 0, oy = h;
                const far = Math.sqrt(w*w + h*h) * 2;
                stripeRotation = (stripeRotation + ROTATION_SPEED) % (2*Math.PI);
                const step = (2*Math.PI)/NUM_WEDGES;
                const rays = [];
                for (let i = 0; i <= NUM_WEDGES; i++) {
                    const angle = i*step + stripeRotation;
                    rays.push({ x: ox + far*Math.cos(angle), y: oy + far*Math.sin(angle) });
                }
                for (let i = 0; i < NUM_WEDGES; i++) {
                    ctx.fillStyle = (i % 2 === 0) ? 'rgba(0,0,0,0.9)' : 'rgba(220,220,220,0.35)';
                    ctx.beginPath();
                    ctx.moveTo(ox, oy);
                    ctx.lineTo(rays[i].x, rays[i].y);
                    ctx.lineTo(rays[i+1].x, rays[i+1].y);
                    ctx.closePath();
                    ctx.fill();
                }
            }

            function resizeCanvas() {
                containerW = graphContainer.clientWidth;
                containerH = graphContainer.clientHeight;
                canvas.width = containerW;
                canvas.height = containerH;
            }
            window.addEventListener('resize', resizeCanvas);
            resizeCanvas();

            function updateAxisDots() {
                axisDots.innerHTML = '';
                if (gameState !== 'playing' && gameState !== 'crashing') return;
                const gameW = gameArea.clientWidth;
                const gameH = gameArea.clientHeight;
                const leftMargin = graphContainer.offsetLeft;
                const topMargin = graphContainer.offsetTop;
                const bottomMargin = gameH - (topMargin + containerH);
                const maxWorldX = points.length > 0 ? points[points.length-1].x : 0;
                const offsetX = currentMultiplier * 30;
                const offsetY = currentMultiplier * 30;
                for (let wx = 0; wx <= maxWorldX + 50; wx += 50) {
                    const screenX = leftMargin + wx * currentScale - offsetX;
                    if (screenX >= leftMargin && screenX <= leftMargin + containerW) {
                        const dot = document.createElement('div');
                        dot.className = 'dot dot-blue';
                        dot.style.left = screenX + 'px';
                        dot.style.top = (gameH - bottomMargin / 2) + 'px';
                        axisDots.appendChild(dot);
                    }
                }
                const maxMultiplier = multiplier + 1;
                for (let wy = 1; wy <= maxMultiplier; wy += 1) {
                    const screenY = topMargin + containerH - (wy - 1) * Y_SCALE * currentScale + offsetY;
                    if (screenY >= topMargin && screenY <= topMargin + containerH) {
                        const dot = document.createElement('div');
                        dot.className = 'dot dot-white';
                        dot.style.left = (leftMargin / 2) + 'px';
                        dot.style.top = screenY + 'px';
                        axisDots.appendChild(dot);
                    }
                }
            }

            function drawGrid() {
                if (!containerW || !containerH) return;
                let maxWorldX = points.length > 0 ? points[points.length-1].x : 0;
                ctx.strokeStyle = '#2f3b6b33';
                ctx.lineWidth = 1;
                for (let wx = 0; wx <= maxWorldX + 50; wx += 50) {
                    let sx = wx * currentScale;
                    if (sx >= 0 && sx <= containerW) {
                        ctx.beginPath();
                        ctx.moveTo(sx, 0);
                        ctx.lineTo(sx, containerH);
                        ctx.strokeStyle = '#3f4a7a22';
                        ctx.stroke();
                    }
                }
                for (let wy = 1; wy <= multiplier + 2; wy += 1) {
                    let sy = containerH - (wy - 1) * Y_SCALE * currentScale;
                    if (sy >= 0 && sy <= containerH) {
                        ctx.beginPath();
                        ctx.moveTo(0, sy);
                        ctx.lineTo(containerW, sy);
                        ctx.strokeStyle = '#3f4a7a22';
                        ctx.stroke();
                    }
                }
            }

            function generateCrash() {
                const r = Math.random();
                if (r < 0.3) return 1.0 + Math.random() * 0.5;
                if (r < 0.6) return 1.5 + Math.random() * 1.0;
                if (r < 0.85) return 2.5 + Math.random() * 2.5;
                return 5.0 + Math.random() * 5.0;
            }

            function startRound() {
                if (animFrame) cancelAnimationFrame(animFrame);
                if (waitingInterval) clearInterval(waitingInterval);

                waitingText.style.display = 'none';
                waitingProgressContainer.style.display = 'none';
                flewAwayDiv.style.display = 'none';
                multiplierBig.style.display = 'block';

                multiplier = 1.0;
                points = [{ x: 0, y: 1.0 }];
                crashPoint = generateCrash();
                gameState = 'playing';
                leftCashed = false;
                rightCashed = false;
                currentScale = 1.0;

                lastPlaneX = 0;
                lastPlaneY = 1.0;
                prevPlaneX = 0;
                prevPlaneY = 1.0;
                lastAngle = 0;

                plane.style.display = 'block';
                radar.style.display = 'none';

                updatePlanePosition();
                refreshAviatorUI();
                animate();
            }

            function updatePlanePosition() {
                let screenX = lastPlaneX * currentScale - PLANE_PIVOT_X;
                let screenY = containerH - (lastPlaneY - 1) * Y_SCALE * currentScale - PLANE_PIVOT_Y;
                plane.style.left = screenX + 'px';
                plane.style.top = screenY + 'px';
            }

            function animate() {
                ctx.clearRect(0, 0, containerW, containerH);
                drawZebraStripes(ctx, containerW, containerH);

                if (gameState === 'playing' && points.length > 0) {
                    let last = points[points.length-1];
                    let worldX = last.x;
                    let worldY = last.y;
                    let maxScaleX = worldX > 0 ? (containerW * 0.85) / worldX : Infinity;
                    let maxScaleY = (worldY - 1) > 0 ? (containerH * 0.85) / ((worldY - 1) * Y_SCALE) : Infinity;
                    let newScale = Math.min(1, maxScaleX, maxScaleY);
                    if (isFinite(newScale) && newScale < currentScale) currentScale = newScale;
                }

                drawGrid();

                if (gameState === 'playing' && points.length > 1) {
                    ctx.beginPath();
                    let first = points[0];
                    ctx.moveTo(first.x * currentScale, containerH - (first.y - 1) * Y_SCALE * currentScale);
                    for (let i = 1; i < points.length; i++) {
                        let p = points[i];
                        ctx.lineTo(p.x * currentScale, containerH - (p.y - 1) * Y_SCALE * currentScale);
                    }
                    ctx.strokeStyle = '#ff5e7d';
                    ctx.lineWidth = 4;
                    ctx.shadowBlur = 16;
                    ctx.shadowColor = '#ff6666';
                    ctx.stroke();

                    let lastPoint = points[points.length-1];
                    ctx.lineTo(lastPoint.x * currentScale, containerH);
                    ctx.lineTo(points[0].x * currentScale, containerH);
                    ctx.closePath();
                    ctx.fillStyle = '#ff5e7d33';
                    ctx.fill();
                    ctx.shadowBlur = 0;
                }

                updateAxisDots();

                if (gameState === 'playing') {
                    multiplier += RATE;
                    if (multiplier > crashPoint) multiplier = crashPoint;

                    let newX = (points.length ? points[points.length-1].x : 0) + PIXELS_PER_FRAME;
                    points.push({ x: newX, y: multiplier });

                    prevPlaneX = lastPlaneX;
                    prevPlaneY = lastPlaneY;
                    lastPlaneX = newX;
                    let oscillate = Math.sin(lastPlaneX * OSC_FREQ) * OSC_AMP;
                    lastPlaneY = multiplier + oscillate;

                    if (prevPlaneX !== lastPlaneX) {
                        lastAngle = Math.atan2(lastPlaneY - prevPlaneY, lastPlaneX - prevPlaneX);
                    }
                    plane.style.transform = `rotate(${lastAngle * 180 / Math.PI}deg)`;
                    updatePlanePosition();

                    multiplierBig.textContent = multiplier.toFixed(2) + 'x';
                    refreshAviatorUI();

                    // Auto cashout check for left card
                    if (leftAutoEnabled && leftActive && !leftCashed && multiplier >= leftAutoMultiplier) {
                        if (myLeftBetId) {
                            socket.emit('cashout', { bet_id: myLeftBetId });
                        }
                    }
                    if (rightAutoEnabled && rightActive && !rightCashed && multiplier >= rightAutoMultiplier) {
                        if (myRightBetId) {
                            socket.emit('cashout', { bet_id: myRightBetId });
                        }
                    }

                    if (multiplier >= crashPoint) {
                        gameState = 'crashing';
                        flewMultiplier.textContent = multiplier.toFixed(2) + 'x';
                        flewAwayDiv.style.display = 'block';
                        multiplierBig.style.display = 'none';
                        addHistoryPoint(crashPoint);
                    }
                } else if (gameState === 'crashing') {
                    lastPlaneX += Math.cos(lastAngle) * flyawaySpeed;
                    lastPlaneY += Math.sin(lastAngle) * flyawaySpeed;
                    updatePlanePosition();

                    let screenX = lastPlaneX * currentScale - PLANE_PIVOT_X;
                    let screenY = containerH - (lastPlaneY - 1) * Y_SCALE * currentScale - PLANE_PIVOT_Y;
                    if (screenX > containerW + 200 || screenX < -200 || screenY < -200 || screenY > containerH + 200) {
                        gameState = 'waiting';
                        plane.style.display = 'none';
                        radar.style.display = 'block';
                        flewAwayDiv.style.display = 'none';
                        axisDots.innerHTML = '';

                        waitingText.style.display = 'block';
                        waitingProgressContainer.style.display = 'block';
                        let width = 100;
                        waitingProgress.style.width = width + '%';
                        if (waitingInterval) clearInterval(waitingInterval);
                        waitingInterval = setInterval(() => {
                            width -= 1;
                            if (width <= 0) {
                                clearInterval(waitingInterval);
                                waitingInterval = null;
                            }
                            waitingProgress.style.width = width + '%';
                        }, 30);
                        setTimeout(() => {
                            if (waitingInterval) clearInterval(waitingInterval);
                            waitingInterval = null;
                            waitingText.style.display = 'none';
                            waitingProgressContainer.style.display = 'none';
                            radar.style.display = 'none';
                            startRound();
                        }, 3000);
                    }
                }

                animFrame = requestAnimationFrame(animate);
            }

            function addHistoryPoint(val) {
                historyMultipliers.unshift(val);
                if (historyMultipliers.length > 20) historyMultipliers.pop();
                historyStrip.innerHTML = '';
                historyMultipliers.forEach((m, idx) => {
                    const pill = document.createElement('div');
                    pill.className = 'history-pill' + (idx === 0 ? ' latest' : '');
                    pill.innerHTML = colorizeDigits(m) + 'x';
                    historyStrip.appendChild(pill);
                });
            }

            function placeLeftBet() {
                if (gamePhase !== 'betting') {
                    showToast('Insufficient time to place bet, wait for the next round');
                    return;
                }
                let balance = parseFloat(balanceDisplay.textContent.replace('KES ', '')) || 0;
                if (balance < leftBetAmount) {
                    showToast('Insufficient funds in your account');
                    return;
                }
                if (myLeftBetId) {
                    showToast('You already have a bet on left');
                    return;
                }
                const oldBalance = balance;
                balanceDisplay.textContent = 'KES ' + (balance - leftBetAmount).toFixed(2);
                balanceSpan.textContent = (balance - leftBetAmount).toFixed(2);
                setButtonLoading(leftActionBtn, true);

                const autoCashout = leftAutoEnabled ? leftAutoMultiplier : null;
                const demo = document.getElementById('demo-mode') && document.getElementById('demo-mode').checked;
                socket.emit('place_bet', { amount: leftBetAmount, auto_cashout: autoCashout, is_demo: demo });

                setTimeout(() => {
                    if (!myLeftBetId) {
                        balanceDisplay.textContent = 'KES ' + oldBalance.toFixed(2);
                        balanceSpan.textContent = oldBalance.toFixed(2);
                        setButtonLoading(leftActionBtn, false);
                    }
                }, 5000);
            }

            function cashoutLeft() {
                if (myLeftBetId && gamePhase === 'flying') {
                    setButtonLoading(leftActionBtn, true);
                    socket.emit('cashout', { bet_id: myLeftBetId });
                }
            }

            function placeRightBet() {
                if (gamePhase !== 'betting') {
                    showToast('Insufficient funds in your account');
                    return;
                }
                let balance = parseFloat(balanceDisplay.textContent.replace('KES ', '')) || 0;
                if (balance < rightBetAmount) {
                    showToast('Insufficient funds in your account');
                    return;
                }
                if (myRightBetId) {
                    showToast('You already have a bet on right');
                    return;
                }
                const oldBalance = balance;
                balanceDisplay.textContent = 'KES ' + (balance - rightBetAmount).toFixed(2);
                balanceSpan.textContent = (balance - rightBetAmount).toFixed(2);
                setButtonLoading(rightActionBtn, true);

                const autoCashout = rightAutoEnabled ? rightAutoMultiplier : null;
                const demo = document.getElementById('demo-mode') && document.getElementById('demo-mode').checked;
                socket.emit('place_bet', { amount: rightBetAmount, auto_cashout: autoCashout, is_demo: demo });

                setTimeout(() => {
                    if (!myRightBetId) {
                        balanceDisplay.textContent = 'KES ' + oldBalance.toFixed(2);
                        balanceSpan.textContent = oldBalance.toFixed(2);
                        setButtonLoading(rightActionBtn, false);
                    }
                }, 5000);
            }

            function cashoutRight() {
                if (myRightBetId && gamePhase === 'flying') {
                    setButtonLoading(rightActionBtn, true);
                    socket.emit('cashout', { bet_id: myRightBetId });
                }
            }

            window.placeLeftBet = placeLeftBet;
            window.placeRightBet = placeRightBet;

            leftActionBtn.addEventListener('click', () => {
                if (leftActive && !leftCashed && gamePhase === 'flying') cashoutLeft();
                else placeLeftBet();
            });

            rightActionBtn.addEventListener('click', () => {
                if (rightActive && !rightCashed && gamePhase === 'flying') cashoutRight();
                else placeRightBet();
            });

            socket.on('bet_placed', (data) => {
                setButtonLoading(leftActionBtn, false);
                setButtonLoading(rightActionBtn, false);
            });

            socket.on('error', (data) => {
                setButtonLoading(leftActionBtn, false);
                setButtonLoading(rightActionBtn, false);
            });

            // Initial history
            historyMultipliers = [1.21, 1.26, 1.11, 1.11, 2.89, 3.64, 1.07, 14.29, 2.15, 2.51, 3.74, 11.98];
            renderHistory();

            // Start waiting screen
            waitingText.style.display = 'block';
            waitingProgressContainer.style.display = 'block';
            multiplierBig.style.display = 'none';
            plane.style.display = 'none';
            radar.style.display = 'none';
            let width = 100;
            waitingProgress.style.width = width + '%';
            waitingInterval = setInterval(() => {
                width -= 1;
                if (width <= 0) {
                    clearInterval(waitingInterval);
                    waitingInterval = null;
                    waitingText.style.display = 'none';
                    waitingProgressContainer.style.display = 'none';
                    startRound();
                }
                waitingProgress.style.width = width + '%';
            }, 30);
        })();

        // Load round history on page load
        fetchRoundHistory();
    </script>
</body>
</html>
"""

LOGIN_TEMPLATE = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>bitpesa – Welcome</title>
    <script src="https://cdn.tailwindcss.com"></script>
    <link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.0.0-beta3/css/all.min.css">
    <link href="https://fonts.googleapis.com/css2?family=Poppins:wght@300;600;800&display=swap" rel="stylesheet">
    <style>
        body {
            margin: 0;
            font-family: 'Poppins', sans-serif;
            background: #0c0c0c;
            color: white;
        }
        #matrixCanvas {
            position: fixed;
            top: 0;
            left: 0;
            width: 100%;
            height: 100%;
            z-index: -1;
            opacity: 0.2;
        }
        /* ================= LOADER ================= */
        #loader {
            position: fixed;
            inset: 0;
            background: #0c0c0c;
            display: flex;
            justify-content: center;
            align-items: center;
            z-index: 9999;
        }
        .loader-content {
            text-align: center;
        }
        .brand {
            opacity: 0.7;
            letter-spacing: 1px;
        }
        .dots {
            margin-top: 15px;
            display: flex;
            gap: 12px;
            justify-content: center;
        }
        .dots span {
            width: 14px;
            height: 14px;
            background: #ff2d2d;
            border-radius: 50%;
            animation: pulse 1.2s infinite ease-in-out;
            box-shadow: 0 0 8px #ff2d2d;
        }
        .dots span:nth-child(2) { animation-delay: 0.2s; }
        .dots span:nth-child(3) { animation-delay: 0.4s; }
        @keyframes pulse {
            0%, 80%, 100% { transform: scale(0.5); opacity: 0.3; }
            40% { transform: scale(1.2); opacity: 1; }
        }
        /* ================= PROMO MODAL (REDESIGNED) ================= */
        #promoModal {
            position: fixed;
            inset: 0;
            background: rgba(0,0,0,0.8);
            display: none;
            justify-content: center;
            align-items: center;
            z-index: 999;
        }
        .promo-card {
            background: linear-gradient(135deg, #1a1a1a, #2a0e0e);
            padding: 30px;
            border-radius: 30px;
            text-align: center;
            width: 90%;
            max-width: 500px;
            animation: popup 0.4s ease;
            border: 2px solid #ff3b3b;
            box-shadow: 0 0 30px rgba(255,59,59,0.5);
        }
        .promo-card .logo-bit { color: #ff3b3b; font-size: 48px; font-weight: 800; }
        .promo-card .logo-pesa { color: white; font-size: 48px; font-weight: 800; }
        .promo-card h2 { color: #ffa0c1; margin: 10px 0; font-size: 22px; }
        .promo-card .welcome-text { font-size: 18px; margin-bottom: 15px; color: #ccc; }
        .social-icons {
            display: flex;
            justify-content: center;
            gap: 20px;
            margin: 20px 0;
            font-size: 30px;
        }
        .social-icons a {
            color: #ffa0c1;
            transition: transform 0.2s;
        }
        .social-icons a:hover {
            transform: scale(1.2);
            color: white;
        }
        .promo-card .refer-text {
            font-size: 24px;
            font-weight: bold;
            color: #f8b83e;
            margin: 15px 0;
        }
        .promo-card button {
            margin-top: 20px;
            padding: 12px 30px;
            border: none;
            border-radius: 40px;
            background: #2cff00;
            color: black;
            font-weight: bold;
            cursor: pointer;
            font-size: 18px;
            box-shadow: 0 0 20px #2cff00;
        }
        @keyframes popup {
            from { transform: scale(0.8); opacity: 0; }
            to { transform: scale(1); opacity: 1; }
        }
        /* ================= MAIN LOGIN UI ================= */
        #mainApp {
            display: none;
            padding: 20px;
            text-align: center;
            max-width: 400px;
            margin: auto;
        }
        .form-box {
            background: #1a1a1a;
            padding: 30px;
            border-radius: 30px;
            max-width: 384px;
            margin: auto;
            border: 1px solid #1a1a1a;
        }
        /* EXACT same styling as register page inputs */
        input {
            background: #2a2a2a !important;
            border: 1px solid #9d65ff !important;
            border-radius: 40px !important;
            color: white !important;
            padding: 12px 16px !important;
            width: 100%;
            margin: 10px 0;
            font-size: 16px;
            box-sizing: border-box;
        }
        input:focus {
            outline: none;
            border-color: #ff5e7d !important;
        }
        button.login-btn {
            width: 100%;
            padding: 14px;
            background: #2cff00;
            border: none;
            color: black;
            border-radius: 40px;
            cursor: pointer;
            font-weight: bold;
            margin-top: 15px;
            font-size: 18px;
            box-shadow: 0 0 20px #2cff00;
        }
        button.login-btn:hover {
            transform: scale(1.02);
        }
        a {
            color: #ffa0c1;
        }
        .text-3xl .logo-bit { color: #ff3b3b !important; }
        .text-3xl .logo-pesa { color: white; }
        #toast-container { position: fixed; top: 20px; right: 20px; z-index: 10000; }
        .toast { background: #ff3b3b; border-left: 4px solid #ef4444; padding: 1rem; border-radius: 0.25rem; margin-bottom: 0.5rem; box-shadow: 0 4px 6px rgba(0,0,0,0.3); color: white; max-width: 300px; }
    </style>
</head>
<body>
    <canvas id="matrixCanvas"></canvas>

    <!-- Loader -->
    <div id="loader">
        <div class="loader-content">
            <p class="brand">Powered by Spribe</p>
            <div class="dots">
                <span></span>
                <span></span>
                <span></span>
            </div>
        </div>
    </div>

    <!-- Promo Modal (Redesigned) -->
    <div id="promoModal">
        <div class="promo-card">
            <div style="margin-bottom: 10px;">
                <span class="logo-bit">bit</span><span class="logo-pesa">pesa</span>
            </div>
            <div class="welcome-text">Welcome to bitpesa – Kenya's #1 Aviator</div>
            <div class="social-icons">
                <a href="#" aria-label="YouTube"><i class="fab fa-youtube"></i></a>
                <a href="https://www.facebook.com/share/1FLy2qf9bz/"><i class="fab fa-facebook"></i></a>
                <a href="#"><i class="fab fa-instagram"></i></a>
                <a href="#" aria-label="X"><i class="fab fa-x-twitter"></i></a>
                <a href="#"><i class="fab fa-tiktok"></i></a>
            </div>
            <div class="refer-text">REFER A FRIEND & EARN UP TO 50K</div>
            <p>REGISTER | REFER & EARN</p>
            <button onclick="enterSite()">CHEZA LEO →</button>
        </div>
    </div>

    <!-- Main Login UI -->
    <div id="mainApp">
        <div class="text-3xl font-bold mb-6"><span class="logo-bit">bit</span><span class="logo-pesa">pesa</span></div>
        <div class="form-box">
            <h2 class="text-xl mb-4">Login</h2>
            <input type="text" id="phone" placeholder="Phone (e.g. +254712345678)">
            <input type="password" id="password" placeholder="Password">
            <div class="text-right mb-2">
                <a href="/forgot-password" class="text-sm">Forgot Password?</a>
            </div>
            <button class="login-btn" onclick="login()" id="loginBtn">Login</button>
            <p class="mt-4">Don't have an account? <a href="/register" class="text-blue-400">Register</a></p>
        </div>
    </div>

    <div id="toast-container"></div>

    <script>
        // Matrix rain (same as before)
        const canvas = document.getElementById('matrixCanvas');
        const ctx = canvas.getContext('2d');
        let width, height;
        function resizeCanvas() {
            width = window.innerWidth;
            height = window.innerHeight;
            canvas.width = width;
            canvas.height = height;
        }
        window.addEventListener('resize', resizeCanvas);
        resizeCanvas();
        const letters = "01アイウエオカキクケコサシスセソタチツテトナニヌネノハヒフヘホマミムメモヤユヨラリルレロワヲン";
        const fontSize = 14;
        const columns = Math.floor(width / fontSize);
        const drops = new Array(columns).fill(1);
        function drawMatrix() {
            ctx.fillStyle = 'rgba(15, 23, 42, 0.05)';
            ctx.fillRect(0, 0, width, height);
            ctx.font = fontSize + 'px monospace';
            for (let i = 0; i < drops.length; i++) {
                const text = letters[Math.floor(Math.random() * letters.length)];
                const x = i * fontSize;
                const y = drops[i] * fontSize;
                const hue = (Math.random() * 360) | 0;
                ctx.fillStyle = `hsl(${hue}, 100%, 60%)`;
                ctx.fillText(text, x, y);
                if (y > height && Math.random() > 0.975) drops[i] = 0;
                drops[i]++;
            }
        }
        setInterval(drawMatrix, 50);

        // Loader + promo flow
        window.addEventListener("load", () => {
            const loader = document.getElementById("loader");
            const promo = document.getElementById("promoModal");

            setTimeout(() => {
                loader.style.opacity = "0";
                loader.style.transition = "0.5s";

                setTimeout(() => {
                    loader.remove();
                    promo.style.display = "flex";
                }, 500);
            }, 1500);
        });

        function enterSite() {
            document.getElementById("promoModal").style.display = "none";
            document.getElementById("mainApp").style.display = "block";
        }

        // Toast
        function showToast(message, type='error') {
            const container = document.getElementById('toast-container');
            const toast = document.createElement('div');
            toast.className = 'toast';
            toast.textContent = message;
            container.appendChild(toast);
            setTimeout(() => toast.remove(), 5000);
        }

        // Login function
        async function login() {
            const btn = document.getElementById('loginBtn');
            btn.disabled = true;
            btn.textContent = 'Logging in...';
            const res = await fetch('/api/login', {
                method: 'POST',
                headers: {'Content-Type': 'application/json'},
                body: JSON.stringify({
                    phone: document.getElementById('phone').value,
                    password: document.getElementById('password').value
                })
            });
            const data = await res.json();
            btn.disabled = false;
            btn.textContent = 'Login';
            if (data.success) {
                window.location.href = '/';
            } else {
                showToast(data.error || 'Login failed');
            }
        }
    </script>
</body>
</html>
"""

REGISTER_TEMPLATE = """
<!DOCTYPE html>
<html>
<head><title>bitpesa – Register</title><script src="https://cdn.tailwindcss.com"></script>
<style>
    #matrixCanvas { position: fixed; top: 0; left: 0; width: 100%; height: 100%; z-index: -1; opacity: 0.2; }
    .register-container { background: #1a1a1a; backdrop-filter: blur(5px); border-radius: 30px; border: 1px solid #1a1a1a; max-width: 384px; margin: auto; padding: 30px; }
    input { background: #2a2a2a !important; border: 1px solid #9d65ff !important; border-radius: 40px !important; color: white !important; padding: 12px 16px !important; width: 100%; margin: 10px 0; }
    #registerBtn { background: #2cff00 !important; color: #000 !important; font-weight: bold; border-radius: 40px; box-shadow: 0 0 20px #2cff00; padding: 14px; width: 100%; }
    #registerBtn:hover { transform: scale(1.02); }
    .password-container { position: relative; }
    .eye-icon { position: absolute; right: 15px; top: 50%; transform: translateY(-50%); cursor: pointer; color: #ffa0c1; }
    a { color: #ffa0c1; }
    .text-3xl .logo-bit { color: #ff3b3b !important; }
    .text-3xl .logo-pesa { color: white; }
</style>
</head>
<body class="bg-[#0f172a] text-white flex items-center justify-center h-screen">
    <canvas id="matrixCanvas"></canvas>
    <div class="register-container rounded-lg">
        <div class="text-3xl font-bold text-center mb-6"><span class="logo-bit">bit</span><span class="logo-pesa">pesa</span></div>
        <h2 class="text-xl mb-4">Register</h2>
        <input type="text" id="phone" placeholder="Phone (e.g. +254712345678)">
        <input type="text" id="nickname" placeholder="Nickname">
        <div class="password-container">
            <input type="password" id="password" placeholder="Password">
            <span class="eye-icon" id="togglePassword">👁️</span>
        </div>
        <input type="text" id="referral" placeholder="Referral code (optional)">
        <button id="registerBtn" onclick="register()" class="flex items-center justify-center">
            <span>Register</span>
            <span class="spinner-small hidden ml-2"></span>
        </button>
        <p class="mt-4 text-center">Already have an account? <a href="/login" class="text-blue-400">Login</a></p>
    </div>
    <div id="toast-container" class="fixed top-5 right-5 z-50"></div>
    <script>
        // Matrix rain (same as login)
        const canvas = document.getElementById('matrixCanvas');
        const ctx = canvas.getContext('2d');
        let width, height;
        function resizeCanvas() { width = window.innerWidth; height = window.innerHeight; canvas.width = width; canvas.height = height; }
        window.addEventListener('resize', resizeCanvas); resizeCanvas();
        const letters = "01アイウエオカキクケコサシスセソタチツテトナニヌネノハヒフヘホマミムメモヤユヨラリルレロワヲン";
        const fontSize = 14; const columns = Math.floor(width / fontSize); const drops = new Array(columns).fill(1);
        function drawMatrix() {
            ctx.fillStyle = 'rgba(15, 23, 42, 0.05)'; ctx.fillRect(0, 0, width, height);
            ctx.font = fontSize + 'px monospace';
            for (let i = 0; i < drops.length; i++) {
                const text = letters[Math.floor(Math.random() * letters.length)];
                const x = i * fontSize; const y = drops[i] * fontSize;
                const hue = (Math.random() * 360) | 0;
                ctx.fillStyle = `hsl(${hue}, 100%, 60%)`;
                ctx.fillText(text, x, y);
                if (y > height && Math.random() > 0.975) drops[i] = 0;
                drops[i]++;
            }
        }
        setInterval(drawMatrix, 50);

        // Eye toggle
        const passwordInput = document.getElementById('password');
        const togglePassword = document.getElementById('togglePassword');
        togglePassword.addEventListener('click', function() {
            const type = passwordInput.getAttribute('type') === 'password' ? 'text' : 'password';
            passwordInput.setAttribute('type', type);
            this.textContent = type === 'password' ? '👁️' : '👁️‍🗨️';
        });

        function showToast(message, type='error') {
            const container = document.getElementById('toast-container');
            const toast = document.createElement('div');
            toast.className = 'bg-[#1e293b] border-l-4 border-red-500 p-4 rounded shadow-lg mb-2 text-white';
            toast.textContent = message;
            container.appendChild(toast);
            setTimeout(() => toast.remove(), 5000);
        }
        function setLoading(isLoading) {
            const btn = document.getElementById('registerBtn');
            const spinner = btn.querySelector('.spinner-small');
            if (isLoading) {
                btn.disabled = true;
                if (!spinner) {
                    const newSpinner = document.createElement('span');
                    newSpinner.className = 'spinner-small border-2 border-t-transparent border-white rounded-full w-4 h-4 inline-block animate-spin ml-2';
                    btn.appendChild(newSpinner);
                }
            } else {
                btn.disabled = false;
                if (spinner) spinner.remove();
            }
        }
        async function register() {
            setLoading(true);
            const res = await fetch('/api/register', {
                method: 'POST',
                headers: {'Content-Type': 'application/json'},
                body: JSON.stringify({
                    phone: document.getElementById('phone').value,
                    nickname: document.getElementById('nickname').value,
                    password: document.getElementById('password').value,
                    referral: document.getElementById('referral').value
                })
            });
            const data = await res.json();
            setLoading(false);
            if (data.success) window.location.href = '/';
            else showToast(data.error || 'Registration failed');
        }
    </script>
</body>
</html>
"""

FORGOT_PASSWORD_TEMPLATE = """
<!DOCTYPE html>
<html>
<head><title>Forgot Password</title><script src="https://cdn.tailwindcss.com"></script>
<style>
    body { background: #0a0a0a; color: white; font-family: 'Inter', sans-serif; }
    .container { background: #1a1a1a; border-radius: 30px; border: 1px solid #1a1a1a; }
    input { background: #2a2a2a; border: 1px solid #9d65ff; border-radius: 30px; color: white; }
    button { background: #2cff00; color: #000; font-weight: bold; border-radius: 40px; box-shadow: 0 0 20px #2cff00; }
    a { color: #ffa0c1; }
</style>
</head>
<body class="flex items-center justify-center h-screen">
    <div class="container p-8 rounded-lg w-96">
        <h2 class="text-xl mb-4">Reset Password</h2>
        <p class="mb-2 text-sm">Enter your phone number. If registered, we'll send a reset link.</p>
        <input type="text" id="phone" placeholder="Phone" class="w-full p-2 mb-4 rounded">
        <button id="resetBtn" onclick="requestReset()" class="w-full py-2 rounded-lg">Send Reset Link</button>
        <p class="mt-4 text-center"><a href="/login" class="text-blue-400">Back to Login</a></p>
    </div>
    <div id="toast-container" class="fixed top-5 right-5 z-50"></div>
    <script>
        async function requestReset() {
            const phone = document.getElementById('phone').value;
            const res = await fetch('/forgot-password', {
                method: 'POST',
                headers: {'Content-Type': 'application/json'},
                body: JSON.stringify({phone})
            });
            const data = await res.json();
            if (data.success) {
                if (data.link) {
                    alert('Reset link generated (demo): ' + data.link);
                    window.location.href = data.link;
                } else {
                    alert('If that phone is registered, we have sent a reset link (demo).');
                }
            } else {
                alert('Error: ' + data.error);
            }
        }
    </script>
</body>
</html>
"""

RESET_PASSWORD_TEMPLATE = """
<!DOCTYPE html>
<html>
<head><title>Reset Password</title><script src="https://cdn.tailwindcss.com"></script>
<style>
    body { background: #0a0a0a; color: white; font-family: 'Inter', sans-serif; }
    .container { background: #1a1a1a; border-radius: 30px; border: 1px solid #1a1a1a; }
    input { background: #2a2a2a; border: 1px solid #9d65ff; border-radius: 30px; color: white; }
    button { background: #2cff00; color: #000; font-weight: bold; border-radius: 40px; box-shadow: 0 0 20px #2cff00; }
</style>
</head>
<body class="flex items-center justify-center h-screen">
    <div class="container p-8 rounded-lg w-96">
        <h2 class="text-xl mb-4">Enter New Password</h2>
        <input type="password" id="password" placeholder="New password (min 8 chars, 1 digit, 1 uppercase)" class="w-full p-2 mb-4 rounded">
        <button id="resetBtn" onclick="resetPassword()" class="w-full py-2 rounded-lg">Reset</button>
    </div>
    <div id="toast-container" class="fixed top-5 right-5 z-50"></div>
    <script>
        async function resetPassword() {
            const password = document.getElementById('password').value;
            const token = window.location.pathname.split('/').pop();
            const res = await fetch(window.location.href, {
                method: 'POST',
                headers: {'Content-Type': 'application/json'},
                body: JSON.stringify({password})
            });
            const data = await res.json();
            if (data.success) {
                alert('Password reset successfully. Please login.');
                window.location.href = '/login';
            } else {
                alert('Error: ' + (data.error || 'Invalid password'));
            }
        }
    </script>
</body>
</html>
"""

DEPOSIT_TEMPLATE = """
<!DOCTYPE html>
<html>
<head><title>Deposit</title><script src="https://cdn.tailwindcss.com"></script>
<style>
    body { background: #0a0a0a; color: white; font-family: 'Inter', sans-serif; }
    .container { background: #1a1a1a; border-radius: 30px; border: 1px solid #1a1a1a; }
    input { background: #2a2a2a; border: 1px solid #9d65ff; border-radius: 30px; color: white; }
    button { background: #2cff00; color: #000; font-weight: bold; border-radius: 40px; box-shadow: 0 0 20px #2cff00; }
</style>
</head>
<body class="p-8">
    <div class="max-w-md mx-auto container p-6 rounded-lg">
        <h1 class="text-2xl mb-4">Deposit</h1>
        <p class="mb-2">Minimum 500 KES</p>
        <input type="number" id="amount" class="w-full p-2 mb-4 rounded" placeholder="Amount">
        <button id="depositBtn" onclick="deposit()" class="w-full px-4 py-2 rounded flex items-center justify-center">
            <span>Deposit</span>
            <span class="spinner-small hidden ml-2"></span>
        </button>
        <p class="mt-4 text-sm text-gray-400">First deposit: 100% bonus up to 20,000 KES</p>
    </div>
    <div id="toast-container" class="fixed top-5 right-5 z-50"></div>
    <script>
        const csrfToken = '{{ session["csrf_token"] }}';
        function showToast(message, type='error') {
            const container = document.getElementById('toast-container');
            const toast = document.createElement('div');
            toast.className = 'bg-[#1e293b] border-l-4 border-red-500 p-4 rounded shadow-lg mb-2 text-white';
            toast.textContent = message;
            container.appendChild(toast);
            setTimeout(() => toast.remove(), 5000);
        }
        function setLoading(isLoading) {
            const btn = document.getElementById('depositBtn');
            const spinner = btn.querySelector('.spinner-small');
            if (isLoading) {
                btn.disabled = true;
                if (!spinner) {
                    const newSpinner = document.createElement('span');
                    newSpinner.className = 'spinner-small border-2 border-t-transparent border-white rounded-full w-4 h-4 inline-block animate-spin ml-2';
                    btn.appendChild(newSpinner);
                }
            } else {
                btn.disabled = false;
                if (spinner) spinner.remove();
            }
        }
        async function deposit() {
            setLoading(true);
            const res = await fetch('/api/deposit', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                    'X-CSRFToken': csrfToken
                },
                body: JSON.stringify({amount: parseFloat(document.getElementById('amount').value)})
            });
            const data = await res.json();
            setLoading(false);
            if (data.success) {
                showToast('Deposit successful! New balance: KES ' + data.new_balance, 'info');
                setTimeout(() => window.location.href = '/', 2000);
            } else showToast('Error: ' + data.error);
        }
    </script>
</body>
</html>
"""

WITHDRAW_TEMPLATE = """
<!DOCTYPE html>
<html>
<head><title>Withdraw</title><script src="https://cdn.tailwindcss.com"></script>
<style>
    body { background: #0a0a0a; color: white; font-family: 'Inter', sans-serif; }
    .container { background: #1a1a1a; border-radius: 30px; border: 1px solid #1a1a1a; }
    input { background: #2a2a2a; border: 1px solid #9d65ff; border-radius: 30px; color: white; }
    button { background: #2cff00; color: #000; font-weight: bold; border-radius: 40px; box-shadow: 0 0 20px #2cff00; }
</style>
</head>
<body class="p-8">
    <div class="max-w-md mx-auto container p-6 rounded-lg">
        <h1 class="text-2xl mb-4">Withdraw</h1>
        <input type="number" id="amount" class="w-full p-2 mb-4 rounded" placeholder="Amount">
        <button id="withdrawBtn" onclick="withdraw()" class="w-full px-4 py-2 rounded flex items-center justify-center">
            <span>Withdraw</span>
            <span class="spinner-small hidden ml-2"></span>
        </button>
    </div>
    <div id="toast-container" class="fixed top-5 right-5 z-50"></div>
    <script>
        const csrfToken = '{{ session["csrf_token"] }}';
        function showToast(message, type='error') {
            const container = document.getElementById('toast-container');
            const toast = document.createElement('div');
            toast.className = 'bg-[#1e293b] border-l-4 border-red-500 p-4 rounded shadow-lg mb-2 text-white';
            toast.textContent = message;
            container.appendChild(toast);
            setTimeout(() => toast.remove(), 5000);
        }
        function setLoading(isLoading) {
            const btn = document.getElementById('withdrawBtn');
            const spinner = btn.querySelector('.spinner-small');
            if (isLoading) {
                btn.disabled = true;
                if (!spinner) {
                    const newSpinner = document.createElement('span');
                    newSpinner.className = 'spinner-small border-2 border-t-transparent border-white rounded-full w-4 h-4 inline-block animate-spin ml-2';
                    btn.appendChild(newSpinner);
                }
            } else {
                btn.disabled = false;
                if (spinner) spinner.remove();
            }
        }
        async function withdraw() {
            setLoading(true);
            const res = await fetch('/api/withdraw', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                    'X-CSRFToken': csrfToken
                },
                body: JSON.stringify({amount: parseFloat(document.getElementById('amount').value)})
            });
            const data = await res.json();
            setLoading(false);
            if (data.success) {
                showToast('Withdrawal request received. New balance: KES ' + data.new_balance, 'info');
                setTimeout(() => window.location.href = '/', 2000);
            } else showToast('Error: ' + data.error);
        }
    </script>
</body>
</html>
"""

ACCOUNT_TEMPLATE = """
<!DOCTYPE html>
<html>
<head><title>Account</title><script src="https://cdn.tailwindcss.com"></script>
<link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.0.0-beta3/css/all.min.css">
<style>
    body { background: #0a0a0a; color: white; font-family: 'Inter', sans-serif; }
    .container { background: #1a1a1a; border-radius: 30px; border: 1px solid #1a1a1a; }
    input, select { background: #2a2a2a; border: 1px solid #9d65ff; border-radius: 30px; color: white; padding: 8px 12px; }
    button { background: #2cff00; color: #000; font-weight: bold; border-radius: 40px; padding: 8px 20px; border: none; cursor: pointer; }
    .avatar-grid {
        display: grid;
        grid-template-columns: repeat(5, 1fr);
        gap: 10px;
        margin: 20px 0;
    }
    .avatar-option {
        font-size: 2rem;
        text-align: center;
        cursor: pointer;
        border: 2px solid transparent;
        border-radius: 10px;
        padding: 5px;
        transition: border 0.2s;
    }
    .avatar-option.selected {
        border-color: #00D084; /* green */
        background: #2a2a2a;
    }
    .current-avatar {
        font-size: 3rem;
        margin: 10px 0;
        text-align: center;
    }
</style>
</head>
<body class="p-8">
    <div class="max-w-md mx-auto container p-6 rounded-lg">
        <h1 class="text-2xl mb-4">Account Settings</h1>
        <div class="current-avatar" id="currentAvatarDisplay">{{ user.avatar }}</div>
        <input type="text" id="nickname" placeholder="Nickname" value="{{ user.nickname }}" class="w-full p-2 mb-4 rounded">
        <input type="text" id="phone" placeholder="Phone" value="{{ user.phone }}" class="w-full p-2 mb-4 rounded">
        <h3 class="text-lg mb-2">Choose Avatar</h3>
        <div class="avatar-grid" id="avatarGrid">
            <div class="avatar-option" data-avatar="👨">👨</div>
            <div class="avatar-option" data-avatar="👩">👩</div>
            <div class="avatar-option" data-avatar="🧑">🧑</div>
            <div class="avatar-option" data-avatar="👦">👦</div>
            <div class="avatar-option" data-avatar="👧">👧</div>
            <div class="avatar-option" data-avatar="🧔">🧔</div>
            <div class="avatar-option" data-avatar="👵">👵</div>
            <div class="avatar-option" data-avatar="👴">👴</div>
            <div class="avatar-option" data-avatar="🦸">🦸</div>
            <div class="avatar-option" data-avatar="🦸‍♀️">🦸‍♀️</div>
            <div class="avatar-option" data-avatar="🦸‍♂️">🦸‍♂️</div>
            <div class="avatar-option" data-avatar="🦹">🦹</div>
            <div class="avatar-option" data-avatar="🦹‍♀️">🦹‍♀️</div>
            <div class="avatar-option" data-avatar="🦹‍♂️">🦹‍♂️</div>
            <div class="avatar-option" data-avatar="🐶">🐶</div>
            <div class="avatar-option" data-avatar="🐱">🐱</div>
            <div class="avatar-option" data-avatar="🐼">🐼</div>
            <div class="avatar-option" data-avatar="🐧">🐧</div>
            <div class="avatar-option" data-avatar="🐨">🐨</div>
            <div class="avatar-option" data-avatar="🦊">🦊</div>
        </div>
        <button id="saveBtn" onclick="saveProfile()" class="w-full mt-4">Save Changes</button>
        <p class="mt-4 text-center"><a href="/" class="text-blue-400">Back to Game</a></p>
    </div>
    <div id="toast-container" class="fixed top-5 right-5 z-50"></div>
    <script>
        const csrfToken = '{{ session["csrf_token"] }}';
        let selectedAvatar = '{{ user.avatar }}';

        // Highlight selected avatar
        document.querySelectorAll('.avatar-option').forEach(el => {
            if (el.dataset.avatar === selectedAvatar) {
                el.classList.add('selected');
            }
            el.addEventListener('click', () => {
                document.querySelectorAll('.avatar-option').forEach(e => e.classList.remove('selected'));
                el.classList.add('selected');
                selectedAvatar = el.dataset.avatar;
                document.getElementById('currentAvatarDisplay').textContent = selectedAvatar;
            });
        });

        function showToast(message, type='success') {
            const container = document.getElementById('toast-container');
            const toast = document.createElement('div');
            toast.className = 'bg-[#1e293b] border-l-4 border-green-500 p-4 rounded shadow-lg mb-2 text-white';
            toast.textContent = message;
            container.appendChild(toast);
            setTimeout(() => toast.remove(), 5000);
        }

        async function saveProfile() {
            const nickname = document.getElementById('nickname').value;
            const phone = document.getElementById('phone').value;
            const res = await fetch('/api/update_profile', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                    'X-CSRFToken': csrfToken
                },
                body: JSON.stringify({ nickname, phone, avatar: selectedAvatar })
            });
            const data = await res.json();
            if (data.success) {
                showToast('Profile updated successfully');
            } else {
                showToast('Error: ' + data.error, 'error');
            }
        }
    </script>
</body>
</html>
"""

GAME_RULES_TEMPLATE = """
<!DOCTYPE html>
<html>
<head><title>Game Rules</title><script src="https://cdn.tailwindcss.com"></script>
<style>
    body { background: #0a0a0a; color: white; font-family: 'Inter', sans-serif; }
    .container { background: #1a1a1a; border-radius: 30px; border: 1px solid #1a1a1a; }
</style>
</head>
<body class="p-8">
    <div class="max-w-2xl mx-auto container p-6 rounded-lg">
        <h1 class="text-2xl mb-4">Game Rules</h1>
        <p>Place bets before the plane takes off. The multiplier increases over time. Cash out before the plane crashes to secure your winnings. If you don't cash out in time, you lose your bet.</p>
        <p class="mt-2">Provably fair: each round's crash point is generated from a secret seed, which is revealed after the round.</p>
    </div>
</body>
</html>
"""

GAME_LIMITS_TEMPLATE = """
<!DOCTYPE html>
<html>
<head><title>Game Limits</title><script src="https://cdn.tailwindcss.com"></script>
<style>
    body { background: #0a0a0a; color: white; font-family: 'Inter', sans-serif; }
    .container { background: #1a1a1a; border-radius: 30px; border: 1px solid #1a1a1a; }
</style>
</head>
<body class="p-8">
    <div class="max-w-2xl mx-auto container p-6 rounded-lg">
        <h1 class="text-2xl mb-4">Game Limits</h1>
        <ul class="list-disc pl-5">
            <li>Min bet: 10 KES</li>
            <li>Max bet: 50,000 KES</li>
            <li>Min deposit: 500 KES</li>
            <li>Min withdrawal: 500 KES</li>
            <li>Max win per round: 1,000,000 KES</li>
        </ul>
    </div>
</body>
</html>
"""

HOW_TO_PLAY_TEMPLATE = """
<!DOCTYPE html>
<html>
<head><title>How to Play</title><script src="https://cdn.tailwindcss.com"></script>
<style>
    body { background: #0a0a0a; color: white; font-family: 'Inter', sans-serif; }
    .container { background: #1a1a1a; border-radius: 30px; border: 1px solid #1a1a1a; }
</style>
</head>
<body class="p-8">
    <div class="max-w-2xl mx-auto container p-6 rounded-lg">
        <h1 class="text-2xl mb-4">How to Play</h1>
        <ol class="list-decimal pl-5">
            <li>Login or Register</li>
            <li>Deposit funds (min 500 KES)</li>
            <li>Place one or two bets per round</li>
            <li>Set an auto cashout multiplier or cash out manually</li>
            <li>Watch the plane fly – the multiplier increases</li>
            <li>Cash out before the plane crashes to win</li>
            <li>Withdraw your winnings (min 500 KES)</li>
        </ol>
    </div>
</body>
</html>
"""

REFER_TEMPLATE = """
<!DOCTYPE html>
<html>
<head><title>Refer and Earn</title><script src="https://cdn.tailwindcss.com"></script>
<style>
    body { background: #0a0a0a; color: white; font-family: 'Inter', sans-serif; }
    .container { background: #1a1a1a; border-radius: 30px; border: 1px solid #1a1a1a; }
</style>
</head>
<body class="p-8">
    <div class="max-w-md mx-auto container p-6 rounded-lg">
        <h1 class="text-2xl mb-4">Refer and Earn</h1>
        <p>Your referral code: <strong class="text-blue-400">{{ user.referral_code }}</strong></p>
        <p class="mt-2">Share this code with friends. When they sign up and make their first deposit, you get a 50 KES bonus instantly!</p>
    </div>
</body>
</html>
"""

FAQ_TEMPLATE = """
<!DOCTYPE html>
<html>
<head><title>FAQ – bitpesa</title><script src="https://cdn.tailwindcss.com"></script>
<style>
    body { background: #0a0a0a; color: white; font-family: 'Inter', sans-serif; }
    .container { background: #1a1a1a; border-radius: 30px; border: 1px solid #1a1a1a; }
    h2 { color: #ff5e7d; }
</style>
</head>
<body class="p-8">
    <div class="max-w-3xl mx-auto container p-6 rounded-lg">
        <h1 class="text-3xl mb-6 text-pink-500">Frequently Asked Questions</h1>
        <div class="space-y-4">
            <div>
                <h2 class="text-xl font-semibold">What is bitpesa?</h2>
                <p>bitpesa is a premier online gaming platform offering the thrilling Aviator crash game. We provide a secure, fair, and exciting environment for players in Kenya and beyond.</p>
            </div>
            <div>
                <h2 class="text-xl font-semibold">How do I deposit?</h2>
                <p>You can deposit via Airtel Money or M‑Pesa. Minimum deposit is 500 KES. Go to the Deposit page, enter amount, and follow the prompts.</p>
            </div>
            <div>
                <h2 class="text-xl font-semibold">How do withdrawals work?</h2>
                <p>Withdrawals are processed after admin approval to ensure security. Minimum withdrawal is 500 KES. Approved funds are sent directly to your mobile money account.</p>
            </div>
            <div>
                <h2 class="text-xl font-semibold">Is the game provably fair?</h2>
                <p>Yes! Each round's crash point is generated from a secret seed, which is revealed after the round. You can verify the fairness using our provably fair system.</p>
            </div>
            <div>
                <h2 class="text-xl font-semibold">Can I set auto cashout?</h2>
                <p>Absolutely. Both bet cards have an auto cashout toggle. Set your desired multiplier and the system will cash out automatically when that multiplier is reached.</p>
            </div>
            <div>
                <h2 class="text-xl font-semibold">Is my data safe?</h2>
                <p>We employ bank‑level security: HTTPS, encrypted cookies, CSRF protection, rate limiting, and regular audits. Your personal and financial information is always protected.</p>
            </div>
            <div>
                <h2 class="text-xl font-semibold">How do I contact support?</h2>
                <p>Use the live chat on the main page or configure a support contact for your deployment.</p>
            </div>
        </div>
    </div>
</body>
</html>
"""

ADMIN_TEMPLATE = """
<!DOCTYPE html>
<html>
<head><title>Admin Panel</title><script src="https://cdn.tailwindcss.com"></script>
<link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.0.0-beta3/css/all.min.css">
<style>
    body { background: #0a0a0a; color: white; font-family: 'Inter', sans-serif; }
    .admin-container { max-width: 1200px; margin: 0 auto; padding: 20px; }
    .tabs { display: flex; gap: 10px; margin-bottom: 20px; }
    .tab { background: #2a2a2a; padding: 10px 20px; border-radius: 30px; cursor: pointer; border: 1px solid #1a1a1a; }
    .tab.active { background: #6b21a8; color: white; }
    .panel { background: #1a1a1a; border-radius: 30px; border: 1px solid #1a1a1a; padding: 20px; display: none; }
    .panel.active { display: block; }
    table { width: 100%; border-collapse: collapse; }
    th, td { padding: 10px; text-align: left; border-bottom: 1px solid #1a1a1a; }
    button { background: #2cff00; color: #000; border: none; padding: 5px 15px; border-radius: 20px; cursor: pointer; font-weight: bold; }
    button.danger { background: #FF3B3B; color: white; }
    input, select { background: #2a2a2a; border: 1px solid #9d65ff; border-radius: 20px; padding: 5px 10px; color: white; }
    .stat-cards { display: flex; gap: 20px; margin-bottom: 20px; }
    .stat-card { background: #2a2a2a; border-radius: 20px; padding: 20px; flex: 1; text-align: center; border: 1px solid #1a1a1a; }
    .stat-card .value { font-size: 2rem; color: #2cff00; }
</style>
</head>
<body>
    <div class="admin-container">
        <h1 class="text-3xl mb-4">Admin Panel</h1>
        <div class="tabs">
            <div class="tab active" data-tab="dashboard">Dashboard</div>
            <div class="tab" data-tab="users">Users</div>
            <div class="tab" data-tab="transactions">Transactions</div>
            <div class="tab" data-tab="analytics">Game Analytics</div>
        </div>

        <!-- Dashboard -->
        <div id="dashboard" class="panel active">
            <h2 class="text-xl mb-4">Overview</h2>
            <div class="stat-cards">
                <div class="stat-card">
                    <div>Total Users</div>
                    <div class="value" id="totalUsers">-</div>
                </div>
                <div class="stat-card">
                    <div>Total Bets</div>
                    <div class="value" id="totalBets">-</div>
                </div>
                <div class="stat-card">
                    <div>Total Wagered</div>
                    <div class="value" id="totalWagered">-</div>
                </div>
                <div class="stat-card">
                    <div>House Edge</div>
                    <div class="value" id="houseEdge">-</div>
                </div>
            </div>
            <h3 class="text-lg mb-2">Recent Rounds</h3>
            <table>
                <thead><tr><th>Round ID</th><th>Crash</th><th>Started</th></tr></thead>
                <tbody id="recentRounds"></tbody>
            </table>
        </div>

        <!-- Users -->
        <div id="users" class="panel">
            <h2 class="text-xl mb-4">User Management</h2>
            <table>
                <thead><tr><th>ID</th><th>Phone</th><th>Nickname</th><th>Balance</th><th>KYC</th><th>Active</th><th>Actions</th></tr></thead>
                <tbody id="userList"></tbody>
            </table>
        </div>

        <!-- Transactions -->
        <div id="transactions" class="panel">
            <h2 class="text-xl mb-4">Transactions</h2>
            <table>
                <thead><tr><th>ID</th><th>User</th><th>Type</th><th>Amount</th><th>Status</th><th>Reference</th><th>Date</th><th>Actions</th></tr></thead>
                <tbody id="transactionList"></tbody>
            </table>
        </div>

        <!-- Analytics -->
        <div id="analytics" class="panel">
            <h2 class="text-xl mb-4">Game Analytics</h2>
            <div>More detailed analytics coming soon...</div>
        </div>
    </div>

    <div id="toast-container" class="fixed top-5 right-5 z-50"></div>

    <script>
        const csrfToken = '{{ session["csrf_token"] }}';
        function showToast(message, type='error') {
            const container = document.getElementById('toast-container');
            const toast = document.createElement('div');
            toast.className = 'bg-[#1e293b] border-l-4 border-red-500 p-4 rounded shadow-lg mb-2 text-white';
            toast.textContent = message;
            container.appendChild(toast);
            setTimeout(() => toast.remove(), 5000);
        }

        // Tab switching
        document.querySelectorAll('.tab').forEach(tab => {
            tab.addEventListener('click', () => {
                document.querySelectorAll('.tab').forEach(t => t.classList.remove('active'));
                document.querySelectorAll('.panel').forEach(p => p.classList.remove('active'));
                tab.classList.add('active');
                document.getElementById(tab.dataset.tab).classList.add('active');
                loadTabData(tab.dataset.tab);
            });
        });

        function loadTabData(tab) {
            if (tab === 'dashboard') loadDashboard();
            if (tab === 'users') loadUsers();
            if (tab === 'transactions') loadTransactions();
            if (tab === 'analytics') loadAnalytics();
        }

        async function loadDashboard() {
            const stats = await (await fetch('/api/admin/game_stats')).json();
            document.getElementById('totalBets').textContent = stats.total_bets;
            document.getElementById('totalWagered').textContent = 'KES ' + stats.total_wagered.toFixed(2);
            document.getElementById('houseEdge').textContent = stats.house_edge + '%';
            const users = await (await fetch('/api/admin/users')).json();
            document.getElementById('totalUsers').textContent = users.length;
            const tbody = document.getElementById('recentRounds');
            tbody.innerHTML = '';
            stats.recent_rounds.forEach(r => {
                tbody.innerHTML += `<tr><td>${r.round_id}</td><td>${r.crash}x</td><td>${new Date(r.started_at).toLocaleString()}</td></tr>`;
            });
        }

        async function loadUsers() {
            const users = await (await fetch('/api/admin/users')).json();
            const tbody = document.getElementById('userList');
            tbody.innerHTML = '';
            users.forEach(u => {
                tbody.innerHTML += `<tr>
                    <td>${u.id}</td>
                    <td>${u.phone}</td>
                    <td>${u.nickname}</td>
                    <td>KES ${u.balance}</td>
                    <td>${u.kyc_verified ? '✅' : '❌'}</td>
                    <td>${u.is_active ? '✅' : '❌'}</td>
                    <td>
                        <button onclick="toggleBan(${u.id}, ${!u.is_active})">${u.is_active ? 'Ban' : 'Unban'}</button>
                    </td>
                </tr>`;
            });
        }

        async function toggleBan(userId, newState) {
            if (!confirm('Are you sure?')) return;
            const res = await fetch(`/api/admin/user/${userId}/toggle_ban`, {
                method: 'POST',
                headers: { 'X-CSRFToken': csrfToken }
            });
            if (res.ok) {
                showToast('User status updated', 'info');
                loadUsers();
            } else {
                showToast('Failed to update');
            }
        }

        async function loadTransactions() {
            const txs = await (await fetch('/api/admin/transactions')).json();
            const tbody = document.getElementById('transactionList');
            tbody.innerHTML = '';
            txs.forEach(t => {
                let actions = '';
                if (t.type === 'withdrawal' && t.status === 'pending') {
                    actions = `<button onclick="approveWithdrawal(${t.id})" class="mr-2">Approve</button><button onclick="rejectWithdrawal(${t.id})" class="danger">Reject</button>`;
                }
                tbody.innerHTML += `<tr>
                    <td>${t.id}</td>
                    <td>${t.user_id}</td>
                    <td>${t.type}</td>
                    <td>KES ${t.amount}</td>
                    <td>${t.status}</td>
                    <td>${t.reference || ''}</td>
                    <td>${new Date(t.created_at).toLocaleString()}</td>
                    <td>${actions}</td>
                </tr>`;
            });
        }

        async function approveWithdrawal(txnId) {
            if (!confirm('Approve this withdrawal?')) return;
            const res = await fetch(`/api/admin/approve_withdrawal/${txnId}`, {
                method: 'POST',
                headers: { 'X-CSRFToken': csrfToken }
            });
            const data = await res.json();
            if (data.success) {
                showToast('Withdrawal approved', 'info');
                loadTransactions();
            } else {
                showToast('Error: ' + data.error);
            }
        }

        async function rejectWithdrawal(txnId) {
            if (!confirm('Reject this withdrawal? Funds will be refunded.')) return;
            const res = await fetch(`/api/admin/reject_withdrawal/${txnId}`, {
                method: 'POST',
                headers: { 'X-CSRFToken': csrfToken }
            });
            const data = await res.json();
            if (data.success) {
                showToast('Withdrawal rejected', 'info');
                loadTransactions();
            } else {
                showToast('Error: ' + data.error);
            }
        }

        function loadAnalytics() {
            // placeholder
        }

        // Initial load
        loadDashboard();
    </script>
</body>
</html>
"""