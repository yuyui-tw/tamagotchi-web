const message = document.querySelector("#message");
const conversation = document.querySelector("#conversation");
const pixelChick = document.querySelector("#pixel-chick");
const actionButtons = [...document.querySelectorAll("[data-action]")];
const restartButton = document.querySelector("#restart-button");
const statNames = ["hunger", "mood", "energy", "cleanliness"];
const actionNames = {
  feed: "餵食",
  play: "玩耍",
  sleep: "睡覺",
  clean: "清潔",
};
const statusNames = {
  critical: "危急",
  hungry: "飢餓",
  sleepy: "睏倦",
  dirty: "髒亂",
  sad: "低落",
  happy: "愉快",
  normal: "正常",
};
const baseChickPixels = Array.from({ length: 18 }, () =>
  Array(18).fill("."),
);
const paintSpans = (color, spans) => {
  spans.forEach(([row, start, end]) => {
    for (let column = start; column <= end; column += 1) {
      baseChickPixels[row][column] = color;
    }
  });
};
paintSpans("K", [
  [0, 11, 14],
  [1, 10, 15],
  [2, 11, 14],
  [3, 10, 15],
  [4, 9, 15],
  [5, 8, 15],
  [6, 6, 16],
  [7, 4, 16],
  [8, 3, 16],
  [9, 3, 16],
  [10, 4, 16],
  [11, 5, 15],
  [12, 6, 14],
  [13, 7, 13],
  [6, 2, 5],
  [7, 1, 6],
  [8, 0, 6],
  [9, 1, 6],
  [10, 2, 6],
  [4, 16, 17],
  [5, 16, 17],
  [7, 7, 12],
  [8, 6, 13],
  [9, 6, 13],
  [10, 7, 12],
  [14, 8, 9],
  [14, 12, 13],
  [15, 8, 9],
  [15, 12, 13],
  [16, 7, 10],
  [16, 11, 14],
]);
paintSpans("W", [
  [2, 12, 13],
  [3, 11, 14],
  [4, 10, 14],
  [5, 9, 14],
  [6, 7, 15],
  [7, 5, 15],
  [8, 4, 15],
  [9, 4, 15],
  [10, 5, 15],
  [11, 6, 14],
  [12, 7, 13],
  [13, 8, 12],
]);
paintSpans("B", [
  [7, 2, 5],
  [8, 1, 5],
  [9, 2, 5],
  [10, 3, 5],
]);
paintSpans("C", [
  [8, 7, 12],
  [9, 7, 12],
  [10, 8, 11],
]);
paintSpans("R", [
  [0, 12, 13],
  [1, 11, 14],
]);
paintSpans("O", [
  [4, 16, 16],
  [5, 16, 16],
]);
paintSpans("Y", [
  [15, 8, 9],
  [15, 12, 13],
  [16, 7, 10],
  [16, 11, 14],
]);
baseChickPixels[4][13] = "I";
baseChickPixels[4][12] = "W";
const pixelColors = {
  Y: "pixel-feet",
  K: "pixel-outline",
  I: "pixel-ink",
  O: "pixel-beak",
  W: "pixel-body",
  B: "pixel-brown",
  C: "pixel-feather",
  L: "pixel-blue",
  D: "pixel-dirt",
  P: "pixel-pink",
  A: "pixel-apple",
  G: "pixel-green",
  Z: "pixel-sleep",
  R: "pixel-red",
  X: "pixel-x",
  V: "pixel-grave",
  T: "pixel-tombstone-text",
};
const ripTombstonePixels = [
  ".......KKKK.......",
  ".....KKVVVVKK.....",
  "....KVVVVVVVVK....",
  "...KVVVVVVVVVVK...",
  "..KVVVVVVVVVVVVK..",
  ".KVVVVVVVVVVVVVVK.",
  "KVVVVVVVVVVVVVVVVK",
  "KVVVVVVVVVVVVVVVVK",
  "KVVVVVVVVVVVVVVVVK",
  "KVVVVVVVVVVVVVVVVK",
  "KVVVVVVVVVVVVVVVVK",
  "KVVVVVVVVVVVVVVVVK",
  "KVVVVVVVVVVVVVVVVK",
  "KVVVVVVVVVVVVVVVVK",
  "KVVVVVVVVVVVVVVVVK",
  "KKKKKKKKKKKKKKKKKK",
  "....G....G....G...",
  "..GGGGGGGGGGGGGG..",
];
const pixelOverlays = {
  happy: [
    [0, 7, "P"],
    [0, 8, "P"],
    [1, 6, "P"],
    [6, 13, "P"],
    [6, 14, "P"],
  ],
  normal: [],
  hungry: [
    [2, 1, "D"],
    [2, 2, "D"],
    [2, 3, "D"],
    [3, 0, "D"],
    [3, 1, "W"],
    [3, 2, "W"],
    [3, 3, "D"],
    [4, 1, "D"],
    [4, 2, "D"],
    [4, 3, "D"],
  ],
  sleepy: [
    [0, 4, "Z"],
    [0, 5, "Z"],
    [0, 6, "Z"],
    [1, 6, "Z"],
    [2, 4, "Z"],
    [2, 5, "Z"],
    [2, 6, "Z"],
    [1, 8, "Z"],
    [4, 12, "K"],
    [4, 13, "K"],
    [4, 14, "K"],
  ],
  dirty: [
    [7, 10, "D"],
    [8, 9, "D"],
    [9, 12, "D"],
    [10, 8, "D"],
    [11, 11, "D"],
    [12, 8, "D"],
  ],
  sad: [
    [5, 14, "L"],
    [6, 14, "L"],
    [7, 13, "L"],
    [8, 13, "L"],
  ],
  critical: [
    [1, 17, "R"],
    [2, 17, "R"],
    [3, 17, "W"],
    [4, 17, "R"],
  ],
  fresh: [
    [11, 1, "L"],
    [12, 0, "L"],
    [12, 1, "W"],
    [12, 2, "L"],
    [13, 1, "L"],
    [14, 2, "W"],
  ],
  energetic: [
    [12, 16, "Y"],
    [13, 15, "Y"],
    [13, 16, "Y"],
    [13, 17, "Y"],
    [14, 16, "Y"],
  ],
  dead: [
    [6, 5, "T"],
    [6, 6, "T"],
    [6, 7, "T"],
    [6, 9, "T"],
    [6, 11, "T"],
    [6, 12, "T"],
    [6, 13, "T"],
    [7, 5, "T"],
    [7, 7, "T"],
    [7, 9, "T"],
    [7, 11, "T"],
    [7, 13, "T"],
    [8, 5, "T"],
    [8, 6, "T"],
    [8, 7, "T"],
    [8, 9, "T"],
    [8, 11, "T"],
    [8, 12, "T"],
    [8, 13, "T"],
    [9, 5, "T"],
    [9, 7, "T"],
    [9, 9, "T"],
    [9, 11, "T"],
    [10, 5, "T"],
    [10, 7, "T"],
    [10, 9, "T"],
    [10, 11, "T"],
  ],
  feed: [
    [1, 2, "G"],
    [2, 1, "A"],
    [2, 2, "A"],
    [2, 3, "A"],
    [3, 0, "A"],
    [3, 1, "A"],
    [3, 2, "A"],
    [3, 3, "A"],
    [4, 1, "A"],
    [4, 2, "A"],
    [4, 3, "A"],
    [2, 7, "P"],
  ],
  play: [
    [11, 1, "L"],
    [11, 2, "L"],
    [12, 0, "L"],
    [12, 1, "W"],
    [12, 2, "L"],
    [13, 1, "L"],
    [13, 2, "L"],
    [6, 8, "P"],
  ],
  sleep: [
    [0, 5, "Z"],
    [0, 6, "Z"],
    [0, 7, "Z"],
    [1, 4, "Z"],
    [1, 5, "Z"],
    [4, 12, "K"],
    [4, 13, "K"],
    [4, 14, "K"],
  ],
  clean: [
    [3, 0, "L"],
    [4, 0, "W"],
    [4, 1, "L"],
    [5, 0, "L"],
    [5, 1, "L"],
    [5, 2, "W"],
    [6, 1, "L"],
    [1, 7, "W"],
    [2, 7, "L"],
    [2, 8, "W"],
  ],
};
let actionInProgress = false;
let petIsDead = false;
let petIsSleeping = false;
let currentPetStatus = "normal";
let latestPet = null;
let interactionTimeout = null;

function drawPixelChick(spriteName, pet = null) {
  const basePixels = spriteName === "dead" ? ripTombstonePixels : baseChickPixels;
  const spritePixels = basePixels.map((row) => [...row]);
  const overlays = new Set();
  if (pet && !pet.is_dead) {
    if (pet.hunger < 30) overlays.add("hungry");
    if (pet.mood < 30) overlays.add("sad");
    else if (pet.mood >= 70) overlays.add("happy");
    if (pet.cleanliness < 30) overlays.add("dirty");
    else if (pet.cleanliness >= 70) overlays.add("fresh");
    if (pet.energy < 30) overlays.add("sleepy");
    else if (pet.energy >= 70) overlays.add("energetic");
    if (
      pet.hunger === 0 ||
      pet.mood === 0 ||
      pet.energy === 0 ||
      pet.cleanliness === 0
    ) {
      overlays.add("critical");
    }
  }
  overlays.add(spriteName);
  overlays.forEach((name) => {
    pixelOverlays[name].forEach(([row, column, color]) => {
      spritePixels[row][column] = color;
    });
  });
  const pixels = document.createDocumentFragment();
  spritePixels.forEach((row, rowIndex) => {
    row.forEach((color, columnIndex) => {
      if (color === ".") {
        return;
      }

      const pixel = document.createElement("span");
      pixel.className = pixelColors[color];
      pixel.style.gridArea = `${rowIndex + 1} / ${columnIndex + 1}`;
      pixels.append(pixel);
    });
  });
  pixelChick.dataset.sprite = spriteName;
  pixelChick.replaceChildren(pixels);
}

drawPixelChick(currentPetStatus);

function addLine(speaker, text) {
  conversation.querySelector(".empty-log")?.remove();
  const line = document.createElement("li");
  line.textContent = `${speaker}：${text}`;
  conversation.append(line);
}

function renderPet(pet, interaction = null) {
  latestPet = pet;
  petIsDead = pet.is_dead;
  petIsSleeping = pet.sleeping;
  currentPetStatus = petIsDead ? "dead" : pet.status;
  document.querySelector("#pet-name").textContent = pet.name;
  for (const name of statNames) {
    document.querySelector(`#${name}`).textContent = pet[name];
  }
  document.querySelector("#status").textContent = pet.is_dead
    ? "死亡"
    : petIsSleeping
      ? "睡眠中"
      : statusNames[pet.status];
  if (petIsDead) {
    if (interactionTimeout !== null) {
      window.clearTimeout(interactionTimeout);
      interactionTimeout = null;
    }
    drawPixelChick("dead", pet);
  } else if (petIsSleeping) {
    if (interactionTimeout !== null) {
      window.clearTimeout(interactionTimeout);
      interactionTimeout = null;
    }
    drawPixelChick("sleep", pet);
  } else if (interaction && pixelOverlays[interaction]) {
    if (interactionTimeout !== null) {
      window.clearTimeout(interactionTimeout);
    }
    drawPixelChick(interaction, pet);
    interactionTimeout = window.setTimeout(() => {
      interactionTimeout = null;
      drawPixelChick(currentPetStatus, latestPet);
    }, 1800);
  } else if (interactionTimeout === null) {
    drawPixelChick(currentPetStatus, pet);
  }
  actionButtons.forEach((button) => {
    button.disabled = petIsDead || petIsSleeping || actionInProgress;
  });
  restartButton.disabled = actionInProgress;
}

async function requestPet(action) {
  const options = action
    ? {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ action }),
      }
    : {};
  const response = await fetch(action ? "/api/pet/action" : "/api/pet", options);
  const result = await response.json();
  if (!response.ok) {
    throw new Error(result.error || "無法更新寵物狀態。");
  }
  renderPet(result, action);
  return result;
}

actionButtons.forEach((button) => {
  button.addEventListener("click", async () => {
    const action = button.dataset.action;
    if (!action || actionInProgress || petIsDead) {
      return;
    }

    actionInProgress = true;
    actionButtons.forEach((actionButton) => {
      actionButton.disabled = true;
    });
    restartButton.disabled = true;
    addLine("你", actionNames[action]);
    try {
      const pet = await requestPet(action);
      message.textContent = pet.message;
      addLine("小雞", pet.message);
    } catch (error) {
      message.textContent = error.message;
      addLine("小雞", error.message);
      await refreshPet();
    } finally {
      actionInProgress = false;
      actionButtons.forEach((actionButton) => {
        actionButton.disabled = petIsDead || petIsSleeping;
      });
      restartButton.disabled = false;
    }
  });
});

restartButton.addEventListener("click", async () => {
  if (actionInProgress) {
    return;
  }

  const nameInput = window.prompt(
    "重新開始並為小雞輸入姓名（最多 20 字）：",
    latestPet?.name || "小雞",
  );
  if (nameInput === null) {
    return;
  }
  const name = nameInput.trim();
  if (!name || name.length > 20) {
    message.textContent = "姓名請輸入 1 到 20 個字。";
    return;
  }
  if (!window.confirm(`將以「${name}」重新開始並清空互動紀錄，確定嗎？`)) {
    return;
  }

  actionInProgress = true;
  actionButtons.forEach((button) => {
    button.disabled = true;
  });
  restartButton.disabled = true;

  try {
    const response = await fetch("/api/pet/restart", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ name }),
    });
    const pet = await response.json();
    if (!response.ok) {
      throw new Error(pet.error || "無法重新開始。");
    }

    renderPet(pet);
    conversation.replaceChildren();
    message.textContent = pet.message;
    addLine("小雞", pet.message);
  } catch (error) {
    message.textContent = error.message;
    addLine("小雞", error.message);
  } finally {
    actionInProgress = false;
    actionButtons.forEach((button) => {
      button.disabled = petIsDead || petIsSleeping;
    });
    restartButton.disabled = false;
  }
});

async function refreshPet() {
  try {
    const pet = await requestPet();
    if (pet.is_dead) {
      message.textContent = "小雞已經死亡，無法再互動。";
    } else if (pet.sleeping) {
      message.textContent =
        `小雞正在睡覺，${Math.ceil(pet.sleep_remaining_seconds)} 秒後醒來。`;
    } else {
      message.textContent = `小雞目前${statusNames[pet.status]}。`;
    }
  } catch (error) {
    message.textContent = error.message;
  }
}

requestPet()
  .then((pet) => {
    const statusMessage = pet.is_dead
      ? "小雞已經死亡，無法再互動。"
      : pet.sleeping
        ? `小雞正在睡覺，${Math.ceil(pet.sleep_remaining_seconds)} 秒後醒來。`
        : `小雞目前${statusNames[pet.status]}。`;
    message.textContent = statusMessage;
    addLine("小雞", statusMessage);
  })
  .catch((error) => {
    message.textContent = error.message;
    addLine("小雞", error.message);
  });

window.setInterval(refreshPet, 1000);
