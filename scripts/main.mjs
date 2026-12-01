import { ligarCompatV14 } from "./compat-v14.mjs";

const MODULE_ID = "jornadas-heroicas-t20";

Hooks.once("init", () => {
	ligarCompatV14();
	console.log(`${MODULE_ID} | Jornadas Heroicas (T20) carregado (Foundry v${game.release?.generation ?? "?"})`);
});
