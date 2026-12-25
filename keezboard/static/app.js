"use strict";

const LOCALE_KEY = "keez:language";
const catalogs = {
  en: {
    language: "Language",
    not_connected: "Not connected",
    connected: "Connected",
    reconnecting: "Reconnecting...",
    private_home_game: "Private home game",
    start_join_room: "Start or join a room",
    create_room: "Create a room",
    display_name: "Your display name",
    create_room_button: "Create room and take a seat",
    join_room: "Join a room",
    room_code: "Room code",
    join_room_button: "Join room",
    network_hint: "Use a PC or tablet connected to the host's home network.",
    room: "Room",
    lobby: "Lobby",
    invite_ai: "Invite AI",
    stop_room: "Stop room",
    start_game: "Start game",
    game_board: "Keez game board",
    your_hand: "Your hand",
    recent_updates: "Recent updates",
    create_new_room: "Create a new room",
    share_link_title: "Share this LAN link with players",
    seats_filled: "{count} of 8 seats filled.",
    layout_selected_later: "Board layout is selected when the game starts.",
    host_label: "host",
    partner: "partner",
    move_up: "Move up",
    move_down: "Move down",
    remove: "Remove",
    lobby_help_host: "As host, you occupy a seat. Reorder seats before starting; opposite seats are partners in even-player games.",
    lobby_help_guest: "Use the room invite on your own browser to claim a seat. The host can reorder seats and start once at least three players have joined.",
    game_over: "Game over - {names} won!",
    stalled: "The game is stalled: no legal moves remain.",
    waiting_reconnect: "Waiting for {name} to reconnect.",
    your_turn: "Your turn",
    turn_of: "{name}'s turn",
    game_in_progress: "Game in progress",
    deal_status: "Deal {deal} · {cards} cards · {layout} · {tracks} track spaces",
    lap_status: "{layout} · {tracks} track spaces per lap",
    private_cards: "Your cards are private; wait for your turn.",
    no_cards: "No cards in hand.",
    select_card: "Select a card to see its legal moves.",
    no_legal_move: "That card has no legal move. Select another card.",
    place_pawn: "Place {name} pawn {pawn} on its start",
    swap_pawn: "Swap {name1} pawn {pawn1} with {name2} pawn {pawn2}",
    split_seven: "Split Seven: {moves}",
    move_pawn: "Move {name} pawn {pawn} by {steps}{backward}",
    backward: " backward",
    custom: "custom",
    degree_piece: "{degrees}° piece",
    seat: "Seat {seat}",
    players_layout: "{count} players · {layout}",
    enter_room_code: "Enter a room code.",
    room_gone: "The room no longer exists.",
    unable_open: "Unable to open room: {message}",
    unable_reopen: "Unable to reopen room: {message}",
    room_not_found: "The room no longer exists.",
  },
  nl: {
    language: "Taal",
    not_connected: "Niet verbonden",
    connected: "Verbonden",
    reconnecting: "Opnieuw verbinden...",
    private_home_game: "Privégame thuis",
    start_join_room: "Start of sluit aan bij een kamer",
    create_room: "Maak een kamer",
    display_name: "Weergavenaam",
    create_room_button: "Maak kamer en neem plaats",
    join_room: "Doe mee",
    room_code: "Kamercode",
    join_room_button: "Deelnemen",
    network_hint: "Gebruik een pc of tablet in het thuisnetwerk van de gastheer.",
    room: "Kamer",
    lobby: "Lobby",
    invite_ai: "AI uitnodigen",
    stop_room: "Kamer stoppen",
    start_game: "Spel starten",
    game_board: "Keez-spelbord",
    your_hand: "Jouw hand",
    recent_updates: "Recente meldingen",
    create_new_room: "Maak een nieuwe kamer",
    share_link_title: "Deel deze LAN-link met spelers",
    seats_filled: "{count} van 8 plaatsen bezet.",
    layout_selected_later: "De bordindeling wordt gekozen wanneer het spel begint.",
    host_label: "gastheer",
    partner: "partner",
    move_up: "Omhoog",
    move_down: "Omlaag",
    remove: "Verwijderen",
    lobby_help_host: "Als gastheer bekleed je een plaats. Rangschik de plaatsen vóór het starten; tegenover elkaar liggende plaatsen zijn partners in spellen met een even aantal spelers.",
    lobby_help_guest: "Gebruik de kameruitnodiging in je eigen browser om een plaats te kiezen. De gastheer kan plaatsen rangschikken en starten zodra minimaal drie spelers zijn toegetreden.",
    game_over: "Einde spel - {names} heeft gewonnen!",
    stalled: "Het spel staat stil: er zijn geen geldige zetten meer.",
    waiting_reconnect: "Wacht tot {name} opnieuw verbinding maakt.",
    your_turn: "Jouw beurt",
    turn_of: "Beurt van {name}",
    game_in_progress: "Spel loopt",
    deal_status: "Ronde {deal} · {cards} kaarten · {layout} · {tracks} vakken",
    lap_status: "{layout} · {tracks} vakken per ronde",
    private_cards: "Je kaarten zijn privé; wacht op je beurt.",
    no_cards: "Geen kaarten in de hand.",
    select_card: "Selecteer een kaart om geldige zetten te zien.",
    no_legal_move: "Deze kaart heeft geen geldige zet. Selecteer een andere kaart.",
    place_pawn: "Plaats pion {pawn} van {name} op de start",
    swap_pawn: "Wissel pion {pawn1} van {name1} met pion {pawn2} van {name2}",
    split_seven: "Zeven verdelen: {moves}",
    move_pawn: "Verplaats pion {pawn} van {name} {steps} vakken",
    backward: " terug",
    custom: "aangepast",
    degree_piece: "{degrees}°-stuk",
    seat: "Plaats {seat}",
    players_layout: "{count} spelers · {layout}",
    enter_room_code: "Voer een kamercode in.",
    room_gone: "De kamer bestaat niet meer.",
    unable_open: "Kan kamer niet openen: {message}",
    unable_reopen: "Kan kamer niet opnieuw openen: {message}",
    room_not_found: "De kamer bestaat niet meer.",
  },
};

function normalizeLocale(value) {
  return value === "en" || value === "nl" ? value : "nl";
}

let locale = normalizeLocale(localStorage.getItem(LOCALE_KEY));

function t(key, params = {}) {
  let text = catalogs[locale][key] || catalogs.en[key] || key;
  for (const [name, value] of Object.entries(params)) {
    text = text.replaceAll(`{${name}}`, String(value));
  }
  return text;
}

const errorTranslations = {
  "Players cannot join after the game has started.": ["Players cannot join after the game has started.", "Spelers kunnen niet deelnemen nadat het spel is gestart."],
  "This room already has eight players.": ["This room already has eight players.", "Deze kamer heeft al acht spelers."],
  "That display name is already in use in this room.": ["That display name is already in use in this room.", "Die weergavenaam wordt al gebruikt in deze kamer."],
  "AI players cannot be invited after the game has started.": ["AI players cannot be invited after the game has started.", "AI-spelers kunnen niet worden uitgenodigd nadat het spel is gestart."],
  "That AI player was not found.": ["That AI player was not found.", "Die AI-speler is niet gevonden."],
  "Seat order is locked after the game starts.": ["Seat order is locked after the game starts.", "De volgorde van plaatsen wordt vergrendeld zodra het spel start."],
  "Seat order must include every player exactly once.": ["Seat order must include every player exactly once.", "De plaatsvolgorde moet elke speler precies één keer bevatten."],
  "This room has already started.": ["This room has already started.", "Deze kamer is al gestart."],
  "A game needs between three and eight players.": ["A game needs between three and eight players.", "Een spel heeft drie tot acht spelers nodig."],
  "There is no active game.": ["There is no active game.", "Er is geen actief spel."],
  "It is not your turn.": ["It is not your turn.", "Je bent niet aan de beurt."],
  "That card is not in your hand.": ["That card is not in your hand.", "Die kaart zit niet in je hand."],
  "That move is not legal.": ["That move is not legal.", "Die zet is niet geldig."],
  "Enter a display name.": ["Enter a display name.", "Voer een weergavenaam in."],
  "Display names must be 24 characters or fewer.": ["Display names must be 24 characters or fewer.", "Weergavenamen mogen maximaal 24 tekens bevatten."],
  "A room is already active. Join it or finish the current game first.": ["A room is already active. Join it or finish the current game first.", "Er is al een actieve kamer. Neem eraan deel of beëindig eerst het huidige spel."],
  "That reconnect token belongs to another display name.": ["That reconnect token belongs to another display name.", "Dat herverbindingstoken hoort bij een andere weergavenaam."],
  "Reconnect to the game before taking a turn.": ["Reconnect to the game before taking a turn.", "Maak opnieuw verbinding met het spel voordat je een zet doet."],
  "Room not found.": ["Room not found.", "Kamer niet gevonden."],
  "A valid player token is required.": ["A valid player token is required.", "Een geldig spelerstoken is vereist."],
  "Only the host can manage this room.": ["Only the host can manage this room.", "Alleen de host kan deze kamer beheren."],
  "Room no longer exists.": ["Room no longer exists.", "De kamer bestaat niet meer."],
};

function localizeErrorDetail(detail) {
  const translations = errorTranslations[detail];
  return translations ? translations[locale === "nl" ? 1 : 0] : detail;
}

function localizeLayout(layout) {
  if (!layout) return "";
  if (locale === "nl") {
    const layouts = {
      custom: "aangepast",
      "four 90-degree pieces": "vier 90-gradenstukken",
      "four 90-degree and two 180-degree pieces": "vier 90-gradenstukken en twee 180-gradenstukken",
      "four 90-degree and four 180-degree pieces": "vier 90-gradenstukken en vier 180-gradenstukken",
    };
    return layouts[layout] || layout;
  }
  return layout;
}

function applyStaticTranslations() {
  document.documentElement.lang = locale;
  document.querySelectorAll("[data-i18n]").forEach((element) => {
    element.textContent = t(element.dataset.i18n);
  });
  document.querySelectorAll("[data-i18n-aria-label]").forEach((element) => {
    element.setAttribute("aria-label", t(element.dataset.i18nAriaLabel));
  });
  const selector = document.getElementById("language-select");
  if (selector) {
    selector.value = locale;
    selector.setAttribute("aria-label", t("language"));
  }
}

const colors = [
  "#de6b45",
  "#487bb2",
  "#d1a42c",
  "#7d5ca6",
  "#3f997d",
  "#c04d79",
  "#607b39",
  "#77828a",
];
const suitSymbols = {
  hearts: ["♥", "red"],
  diamonds: ["♦", "red"],
  clubs: ["♣", "black"],
  spades: ["♠", "black"],
};
function localizedSuit(suit) {
  if (locale !== "nl") return suit;
  return { hearts: "harten", diamonds: "ruiten", clubs: "klaveren", spades: "schoppen" }[suit] || suit;
}
const landing = document.getElementById("landing");
const roomView = document.getElementById("room");
const lobbyView = document.getElementById("lobby");
const gameView = document.getElementById("game");
const errorView = document.getElementById("error");
const connectionView = document.getElementById("connection");
let gameState = null;
let roomCode = "";
let playerToken = "";
let hostToken = "";
let socket = null;
let reconnectTimer = null;
let selectedCardId = "";
let inviteUrl = "";

function playerTokenKey(code) {
  return `keez:${code}:player`;
}

function hostTokenKey(code) {
  return `keez:${code}:host`;
}

function showError(message) {
  errorView.textContent = message;
  errorView.hidden = !message;
}

async function request(path, options = {}) {
  const headers = new Headers(options.headers || {});
  headers.set("Content-Type", "application/json");
  if (playerToken) headers.set("X-Player-Token", playerToken);
  if (hostToken) headers.set("X-Host-Token", hostToken);
  const response = await fetch(path, { ...options, headers });
  const payload = await response.json();
  if (!response.ok) {
    const detail = payload.detail || `Request failed (${response.status}).`;
    const localizedDetail = Array.isArray(detail)
      ? detail.map((item) => item.msg).join(", ")
      : localizeErrorDetail(detail);
    const error = new Error(
      localizedDetail,
    );
    error.status = response.status;
    throw error;
  }
  return payload;
}

function saveRoomCredentials(code, player, host) {
  roomCode = code;
  playerToken = player;
  hostToken = host || "";
  localStorage.setItem("keez:active-room", code);
  localStorage.setItem(playerTokenKey(code), player);
  if (host) localStorage.setItem(hostTokenKey(code), host);
}

async function openRoom(code, token) {
  const normalized = code.trim().toUpperCase();
  if (!normalized) throw new Error(t("enter_room_code"));
  const result = await request(`/api/rooms/${encodeURIComponent(normalized)}/state`, {
    headers: { "X-Player-Token": token },
  });
  gameState = result;
  roomCode = normalized;
  playerToken = token;
  hostToken = localStorage.getItem(hostTokenKey(normalized)) || "";
  inviteUrl = result.invite_url || localStorage.getItem(`keez:${normalized}:invite`) || "";
  if (inviteUrl) localStorage.setItem(`keez:${normalized}:invite`, inviteUrl);
  landing.hidden = true;
  roomView.hidden = false;
  render();
  connect();
}

function connect() {
  if (!roomCode || !playerToken) return;
  if (socket) {
    const previous = socket;
    socket = null;
    previous.close();
  }
  if (reconnectTimer) clearTimeout(reconnectTimer);
  const scheme = location.protocol === "https:" ? "wss:" : "ws:";
  socket = new WebSocket(
    `${scheme}//${location.host}/ws/${encodeURIComponent(roomCode)}`,
  );
  const activeSocket = socket;
  activeSocket.onopen = () => {
    activeSocket.send(playerToken);
    connectionView.textContent = t("connected");
    connectionView.classList.add("online");
  };
  activeSocket.onmessage = (event) => {
    gameState = JSON.parse(event.data);
    render();
  };
  activeSocket.onclose = (event) => {
    if (socket !== activeSocket) return;
    if (event.code === 1008) {
      showStoppedRoom();
      return;
    }
    connectionView.textContent = t("reconnecting");
    connectionView.classList.remove("online");
    reconnectTimer = setTimeout(connect, 1600);
  };
  activeSocket.onerror = () => activeSocket.close();
}

function render() {
  if (!gameState) return;
  landing.hidden = true;
  roomView.hidden = false;
  document.getElementById("room-code").textContent = gameState.code;
  const invite = document.getElementById("invite");
  const sharedUrl = inviteUrl || `${location.origin}/?room=${gameState.code}`;
  invite.href = sharedUrl;
  invite.textContent = sharedUrl;
  invite.title = t("share_link_title");

  const isLobby = gameState.status === "lobby";
  lobbyView.hidden = !isLobby;
  gameView.hidden = isLobby;
  if (isLobby) {
    renderLobby();
    return;
  }
  renderGame();
}

function renderLobby() {
  const players = gameState.players;
  document.getElementById("layout-description").textContent =
    `${t("seats_filled", { count: players.length })} ${localizeLayout(gameState.layout) || t("layout_selected_later")}`;
  const list = document.getElementById("seat-list");
  list.replaceChildren();
  players.forEach((player, index) => {
    const item = document.createElement("li");
    const partner = player.partner_id
      ? players.find((candidate) => candidate.id === player.partner_id)
      : null;
    item.append(document.createTextNode(`${player.name}${player.id === gameState.host_player_id ? ` (${t("host_label")})` : ""}`));
    if (partner) {
      const partnerLabel = document.createElement("span");
      partnerLabel.className = "muted";
      partnerLabel.textContent = ` — ${t("partner")}: ${partner.name}`;
      item.append(partnerLabel);
    }
    if (gameState.host) {
      const tools = document.createElement("span");
      tools.className = "seat-tools";
      for (const [label, delta] of [["↑", -1], ["↓", 1]]) {
        const button = document.createElement("button");
        button.type = "button";
        button.textContent = label;
        button.setAttribute("aria-label", `${label === "↑" ? t("move_up") : t("move_down")} ${player.name}`);
        button.disabled = index + delta < 0 || index + delta >= players.length;
        button.addEventListener("click", () => moveSeat(index, delta));
        tools.append(button);
      }
      item.append(tools);
      if (player.is_ai) {
        const remove = document.createElement("button");
        remove.type = "button";
        remove.textContent = t("remove");
        remove.setAttribute("aria-label", `${t("remove")} ${player.name}`);
        remove.addEventListener("click", () => removeAi(player.id));
        item.append(remove);
      }
    }
    list.append(item);
  });
  const start = document.getElementById("start-button");
  start.hidden = !gameState.host;
  start.disabled = players.length < 3 || players.length > 8;
  const inviteAi = document.getElementById("invite-ai-button");
  inviteAi.hidden = !gameState.host;
  inviteAi.disabled = players.length >= 8;
  inviteAi.onclick = inviteAiPlayer;
  document.getElementById("stop-room-button").hidden = !gameState.host;
  document.getElementById("lobby-help").textContent = gameState.host
    ? t("lobby_help_host")
    : t("lobby_help_guest");
}

async function moveSeat(index, delta) {
  const ids = gameState.players.map((player) => player.id);
  const target = index + delta;
  [ids[index], ids[target]] = [ids[target], ids[index]];
  try {
    gameState = await request(`/api/rooms/${roomCode}/seats`, {
      method: "PUT",
      body: JSON.stringify({ player_ids: ids }),
    });
    render();
  } catch (error) {
    showError(error.message);
  }
}

async function inviteAiPlayer() {
  try {
    gameState = await request(`/api/rooms/${roomCode}/ai`, { method: "POST" });
    render();
  } catch (error) {
    showError(error.message);
  }
}

async function removeAi(playerId) {
  try {
    gameState = await request(`/api/rooms/${roomCode}/ai/${encodeURIComponent(playerId)}`, {
      method: "DELETE",
    });
    render();
  } catch (error) {
    showError(error.message);
  }
}

function renderGame() {
  const current = gameState.players.find((player) => player.id === gameState.current_player_id);
  const ownPlayer = gameState.players.find((player) => player.is_you);
  const turnStatus = document.getElementById("turn-status");
  if (gameState.status === "finished") {
    const winners = gameState.players
      .filter((player) => gameState.winner_player_ids.includes(player.id))
      .map((player) => player.name);
    turnStatus.textContent = t("game_over", { names: winners.join(locale === "nl" ? " en " : " and ") });
  } else if (gameState.status === "stalled") {
    turnStatus.textContent = t("stalled");
  } else if (gameState.waiting_for_reconnect && current) {
    turnStatus.textContent = t("waiting_reconnect", { name: current.name });
  } else if (current && current.is_you) {
    turnStatus.textContent = t("your_turn");
  } else if (current) {
    turnStatus.textContent = t("turn_of", { name: current.name });
  } else {
    turnStatus.textContent = t("game_in_progress");
  }
  document.getElementById("deal-status").textContent =
    gameState.status === "playing"
      ? t("deal_status", {
          deal: gameState.deal_number,
          cards: gameState.hand_size,
          layout: localizeLayout(gameState.layout),
          tracks: gameState.track_length,
        })
      : t("lap_status", { layout: localizeLayout(gameState.layout), tracks: gameState.track_length });
  renderBoard();
  renderLegend();
  renderHand(ownPlayer);
  renderNotices();
  document.getElementById("new-room-button").hidden =
    !gameState.host || !["finished", "stalled"].includes(gameState.status);
  document.getElementById("stop-game-button").hidden = !gameState.host;
}

function renderHand(player) {
  const hand = document.getElementById("hand");
  hand.replaceChildren();
  const cards = player ? player.hand || [] : [];
  const isTurn = player && player.id === gameState.current_player_id && gameState.status === "playing";
  cards.forEach((card) => {
    const [symbol, color] = suitSymbols[card.suit];
    const button = document.createElement("button");
    button.type = "button";
    button.className = `card ${color}${card.id === selectedCardId ? " selected" : ""}`;
    button.textContent = `${card.rank}${symbol}`;
    button.disabled = !isTurn;
    button.title = locale === "nl"
      ? `${card.rank} ${localizedSuit(card.suit)}`
      : `${card.rank} of ${card.suit}`;
    button.addEventListener("click", () => {
      selectedCardId = selectedCardId === card.id ? "" : card.id;
      renderHand(player);
    });
    hand.append(button);
  });

  const actions = document.getElementById("action-list");
  actions.replaceChildren();
  if (!isTurn) {
    actions.append(messageNode(cards.length ? t("private_cards") : t("no_cards")));
    return;
  }
  const available = gameState.legal_actions.filter((action) => action.card_id === selectedCardId);
  if (!selectedCardId) {
    actions.append(messageNode(t("select_card")));
    return;
  }
  if (!available.length) {
    actions.append(messageNode(t("no_legal_move")));
    return;
  }
  available.forEach((action) => {
    const button = document.createElement("button");
    button.type = "button";
    button.textContent = describeAction(action);
    button.addEventListener("click", () => submitAction(action));
    actions.append(button);
  });
}

function describeAction(action) {
  const owners = new Map(gameState.players.map((player) => [player.id, player.name]));
  if (action.type === "setup") {
    const move = action.moves[0];
    return t("place_pawn", { name: owners.get(move.player_id), pawn: move.pawn + 1 });
  }
  if (action.type === "swap") {
    const move = action.moves[0];
    return t("swap_pawn", {
      name1: owners.get(move.player_id),
      pawn1: move.pawn + 1,
      name2: owners.get(move.target_player_id),
      pawn2: move.target_pawn + 1,
    });
  }
  if (action.type === "split") {
    const separator = locale === "nl" ? " + " : " + ";
    const moves = action.moves.map((move) =>
      locale === "nl"
        ? `pion ${move.pawn + 1} van ${owners.get(move.player_id)} met ${move.steps}`
        : `${owners.get(move.player_id)} pawn ${move.pawn + 1} by ${move.steps}`,
    ).join(separator);
    return t("split_seven", { moves });
  }
  const move = action.moves[0];
  return t("move_pawn", {
    name: owners.get(move.player_id),
    pawn: move.pawn + 1,
    steps: Math.abs(move.steps),
  }) + (move.steps < 0 ? t("backward") : "");
}

function messageNode(text) {
  const paragraph = document.createElement("p");
  paragraph.textContent = text;
  return paragraph;
}

async function submitAction(action) {
  showError("");
  try {
    const result = await request(`/api/rooms/${roomCode}/move`, {
      method: "POST",
      body: JSON.stringify({ action }),
    });
    gameState = result;
    selectedCardId = "";
    render();
  } catch (error) {
    showError(error.message);
  }
}

function renderNotices() {
  const list = document.getElementById("notices");
  list.replaceChildren();
  for (const notice of [...gameState.notices].reverse()) {
    const item = document.createElement("li");
    item.textContent =
      typeof notice === "string"
        ? notice
        : notice[locale] || notice.en || notice.nl || "";
    list.append(item);
  }
}

function renderLegend() {
  const legend = document.getElementById("player-legend");
  legend.replaceChildren();
  gameState.players.forEach((player, index) => {
    const item = document.createElement("span");
    item.className = "legend-item";
    const dot = document.createElement("span");
    dot.className = "legend-dot";
    dot.style.backgroundColor = colors[index % colors.length];
    const pieceType = gameState.piece_types[player.seat];
    const pieceLabel = pieceType === "custom"
      ? t("custom")
      : t("degree_piece", { degrees: pieceType });
    item.append(
      dot,
      document.createTextNode(`${t("seat", { seat: player.seat + 1 })}: ${player.name} (${pieceLabel})`),
    );
    legend.append(item);
  });
}

function renderBoard() {
  const svg = document.getElementById("board");
  svg.replaceChildren();
  const playerCount = gameState.players.length;
  const trackLength = gameState.track_length;
  const bySeat = [...gameState.players].sort((a, b) => a.seat - b.seat);
  const coordinates = [];
  const radius = 350;
  const seatGeometry = [];
  const totalPieceWeight = gameState.piece_types.reduce(
    (total, pieceType) => total + (pieceType === "180" ? 2 : 1),
    0,
  );
  let cumulativePieceWeight = 0;
  for (const player of bySeat) {
    const pieceType = gameState.piece_types[player.seat];
    const weight = pieceType === "180" ? 2 : 1;
    seatGeometry[player.seat] = {
      start: -Math.PI / 2 + Math.PI * 2 * cumulativePieceWeight / totalPieceWeight,
      span: Math.PI * 2 * weight / totalPieceWeight,
    };
    cumulativePieceWeight += weight;
  }
  const smallestTrackStep = Math.min(
    ...seatGeometry.map(({ span }) => span / 16),
  );
  for (let index = 0; index < trackLength; index += 1) {
    const seat = Math.floor(index / 16) % playerCount;
    const positionInSeat = index % 16;
    const angle = seatGeometry[seat].start + seatGeometry[seat].span * positionInSeat / 16;
    coordinates.push([400 + Math.cos(angle) * radius, 400 + Math.sin(angle) * radius]);
  }
  const path = svgElement("polyline", {
    points: [...coordinates, coordinates[0]].map(([x, y]) => `${x},${y}`).join(" "),
    fill: "none",
    stroke: "#9eacb3",
    "stroke-width": 3,
    "stroke-linejoin": "round",
  });
  svg.append(path);
  const cellRadius = Math.min(12, Math.max(4, radius * smallestTrackStep * 0.43));
  const pawnRadius = Math.min(8, cellRadius * 0.82);

  for (let global = 0; global < trackLength; global += 1) {
    const [x, y] = coordinates[global];
    const owner = bySeat[Math.floor(global / 16) % playerCount];
    const circle = svgElement("circle", {
      cx: x,
      cy: y,
      r: cellRadius,
      fill: tint(colors[owner.seat % colors.length]),
      stroke: colors[owner.seat % colors.length],
      class: global % 16 === 0 ? "track-cell start-cell" : "track-cell",
    });
    svg.append(circle);
    const label = svgElement("text", { x, y, class: "cell-label" });
    label.textContent = `${owner.seat + 1}`;
    svg.append(label);
  }

  for (const player of bySeat) {
    const color = colors[player.seat % colors.length];
    const startGlobal = (player.seat * 16) % trackLength;
    const [startX, startY] = coordinates[startGlobal];
    const vectorLength = Math.hypot(400 - startX, 400 - startY) || 1;
    const inwardX = (400 - startX) / vectorLength;
    const inwardY = (400 - startY) / vectorLength;
    const { start, span } = seatGeometry[player.seat];
    const angle = start + span / 2;
    const waitCenterX = 400 + Math.cos(angle) * 145;
    const waitCenterY = 400 + Math.sin(angle) * 145;
    const homePositions = [];
    const waitingPositions = [];
    for (let pawn = 0; pawn < 4; pawn += 1) {
      homePositions.push([
        startX + inwardX * (31 + pawn * 27),
        startY + inwardY * (31 + pawn * 27),
      ]);
      waitingPositions.push([
        waitCenterX + (pawn % 2 === 0 ? -1 : 1) * 12,
        waitCenterY + (pawn < 2 ? -1 : 1) * 12,
      ]);
    }
    for (const [x, y] of homePositions) {
      svg.append(svgElement("circle", {
        cx: x,
        cy: y,
        r: 12,
        fill: tint(color),
        stroke: color,
        class: "home-cell",
      }));
    }
    for (const [x, y] of waitingPositions) {
      svg.append(svgElement("circle", {
        cx: x,
        cy: y,
        r: 12,
        fill: "#fff",
        stroke: color,
        class: "waiting-cell",
      }));
    }
    for (let pawn = 0; pawn < 4; pawn += 1) {
      const position = player.pawns[pawn];
      let x;
      let y;
      if (position === -1) {
        [x, y] = waitingPositions[pawn];
      } else if (position < trackLength) {
        const global = (player.seat * 16 + position) % trackLength;
        [x, y] = coordinates[global];
      } else {
        const homeIndex = position - trackLength;
        [x, y] = homePositions[homeIndex];
      }
      svg.append(svgElement("circle", {
        cx: x,
        cy: y,
        r: pawnRadius,
        fill: color,
        class: "pawn-token",
      }));
      const number = svgElement("text", {
        x,
        y: y + 0.5,
        fill: "#fff",
        "font-size": Math.max(5, pawnRadius * 1.1),
        "font-weight": 700,
        "text-anchor": "middle",
        "dominant-baseline": "central",
      });
      number.textContent = `${pawn + 1}`;
      svg.append(number);
    }
  }

  const title = svgElement("text", { x: 400, y: 390, class: "board-title" });
  title.textContent = "KEEZ";
  svg.append(title);
  const subtitle = svgElement("text", {
    x: 400,
    y: 420,
    fill: "#596a75",
    "font-size": 13,
    "text-anchor": "middle",
  });
  subtitle.textContent = t("players_layout", { count: playerCount, layout: localizeLayout(gameState.layout) });
  svg.append(subtitle);
}

function svgElement(name, attributes) {
  const element = document.createElementNS("http://www.w3.org/2000/svg", name);
  for (const [key, value] of Object.entries(attributes)) element.setAttribute(key, value);
  return element;
}

function tint(hex) {
  const value = Number.parseInt(hex.slice(1), 16);
  const red = Math.round(((value >> 16) & 255) * 0.28 + 255 * 0.72);
  const green = Math.round(((value >> 8) & 255) * 0.28 + 255 * 0.72);
  const blue = Math.round((value & 255) * 0.28 + 255 * 0.72);
  return `rgb(${red}, ${green}, ${blue})`;
}

document.getElementById("create-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  showError("");
  const form = new FormData(event.currentTarget);
  try {
    const result = await request("/api/rooms", {
      method: "POST",
      body: JSON.stringify({ display_name: form.get("display_name") }),
    });
    saveRoomCredentials(result.state.code, result.player_token, result.host_token);
    gameState = result.state;
    inviteUrl = result.invite_url;
    localStorage.setItem(`keez:${gameState.code}:invite`, inviteUrl);
    history.replaceState(null, "", `/?room=${gameState.code}&name=${encodeURIComponent(result.state.players[0].name)}`);
    render();
    connect();
  } catch (error) {
    showError(error.message);
  }
});

document.getElementById("join-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  showError("");
  const form = new FormData(event.currentTarget);
  const code = String(form.get("code")).trim().toUpperCase();
  const params = new URLSearchParams(location.search);
  const isRoomInvite = params.has("room") && !params.has("name");
  const previousToken = isRoomInvite ? "" : localStorage.getItem(playerTokenKey(code)) || "";
  try {
    const result = await request(`/api/rooms/${encodeURIComponent(code)}/join`, {
      method: "POST",
      body: JSON.stringify({
        display_name: form.get("display_name"),
        player_token: previousToken || null,
      }),
    });
    saveRoomCredentials(code, result.player_token, localStorage.getItem(hostTokenKey(code)) || "");
    gameState = result.state;
    inviteUrl = result.invite_url || "";
    if (inviteUrl) localStorage.setItem(`keez:${code}:invite`, inviteUrl);
    history.replaceState(
      null,
      "",
      `/?room=${gameState.code}&name=${encodeURIComponent(result.state.players.find((player) => player.is_you).name)}`,
    );
    render();
    connect();
  } catch (error) {
    showError(error.message);
  }
});

document.getElementById("start-button").addEventListener("click", async () => {
  showError("");
  try {
    gameState = await request(`/api/rooms/${roomCode}/start`, { method: "POST" });
    render();
  } catch (error) {
    showError(error.message);
  }
});

document.getElementById("new-room-button").addEventListener("click", () => {
  resetRoomView();
});

async function stopRoom() {
  showError("");
  try {
    await request(`/api/rooms/${roomCode}/stop`, { method: "POST" });
    showStoppedRoom();
  } catch (error) {
    showError(error.message);
  }
}

document.getElementById("stop-room-button").addEventListener("click", stopRoom);
document.getElementById("stop-game-button").addEventListener("click", stopRoom);

function resetRoomView() {
  if (socket) {
    const previous = socket;
    socket = null;
    previous.close();
  }
  localStorage.removeItem("keez:active-room");
  gameState = null;
  roomCode = "";
  playerToken = "";
  hostToken = "";
  inviteUrl = "";
  roomView.hidden = true;
  landing.hidden = false;
  history.replaceState(null, "", "/");
}

function showStoppedRoom() {
  resetRoomView();
  showError(t("room_gone"));
}

async function boot() {
  const params = new URLSearchParams(location.search);
  const code = params.get("room") || localStorage.getItem("keez:active-room");
  const playerName = params.get("name");
  document.getElementById("join-form").elements.code.value = code || "";
  if (!code) return;
  const normalized = code.toUpperCase();
  if (params.has("room") && !playerName) {
    try {
      await request(`/api/rooms/${encodeURIComponent(normalized)}/state`);
    } catch (error) {
      if (error.status === 404) showError(t("room_gone"));
      else if (error.status !== 401) showError(t("unable_open", { message: error.message }));
    }
    return;
  }
  const token = localStorage.getItem(playerTokenKey(normalized));
  try {
    if (!token && !playerName) {
      await request(`/api/rooms/${encodeURIComponent(normalized)}/state`);
      return;
    }
    if (playerName) {
      const result = await request(`/api/rooms/${encodeURIComponent(normalized)}/join`, {
        method: "POST",
        body: JSON.stringify({
          display_name: playerName,
          player_token: token || null,
          reconnect_by_name: true,
        }),
      });
      saveRoomCredentials(
        normalized,
        result.player_token,
        localStorage.getItem(hostTokenKey(normalized)) || "",
      );
      gameState = result.state;
      inviteUrl = result.invite_url || "";
      if (inviteUrl) localStorage.setItem(`keez:${normalized}:invite`, inviteUrl);
      history.replaceState(
        null,
        "",
        `/?room=${normalized}&name=${encodeURIComponent(playerName)}`,
      );
      render();
      connect();
    } else {
      await openRoom(code, token);
    }
  } catch (error) {
    if (error.status === 404) {
      localStorage.removeItem(playerTokenKey(normalized));
      showError(t("room_gone"));
    } else if (error.status === 401) {
      if (playerName) {
        localStorage.removeItem(playerTokenKey(normalized));
      }
      if (playerName) showError(t("unable_reopen", { message: error.message }));
    } else {
      showError(t("unable_reopen", { message: error.message }));
    }
  }
}

document.getElementById("language-select").addEventListener("change", (event) => {
  locale = normalizeLocale(event.currentTarget.value);
  localStorage.setItem(LOCALE_KEY, locale);
  applyStaticTranslations();
  render();
});

applyStaticTranslations();
boot();
