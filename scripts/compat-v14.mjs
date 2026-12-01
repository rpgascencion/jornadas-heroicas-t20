/**
 * Compatibilidade com Foundry v14 / Tormenta20 1.6+.
 *
 * Na 1.6 o sistema guarda os dados de "Efeito de Uso" e "Fim de Cena" em campos
 * próprios (system.onuse, system.abilityUse, duration.expiry), e não mais em
 * flags.tormenta20. Como compêndios de módulos não passam pela migração de mundo,
 * convertemos esses efeitos automaticamente em preCreateItem e preCreateActor
 * seguindo as mesmas regras da migração oficial do sistema Tormenta20.
 *
 * Na v13 este arquivo não faz nada.
 */
const MODULE_ID = "coracao-de-rubi-t20";
const TIPOS = ["self", "ability", "attack", "consumable", "equipment", "power", "skill", "spell"];

function converterEfeito(e, itemType, itemTipo) {
	const fl = e?.flags?.tormenta20;
	if (!fl || (!fl.onuse && !fl.durationScene)) return e;
	const out = foundry.utils.deepClone(e);
	if (fl.onuse) {
		const ehMagia = itemType === "magia" || (itemType === "consumivel" && itemTipo === "scroll");
		const tipos = ehMagia && !out.duration?.rounds && !out.duration?.seconds
			? ["self"]
			: TIPOS.filter((k) => fl[k]);
		const nomes = String(fl.items ?? "").replaceAll(",", ";").split(";").map((i) => i.trim()).filter(Boolean);
		out.disabled = true;
		out.system = {
			...(out.system ?? {}),
			onuse: true,
			abilityUse: {
				automatic: !e.disabled,
				aumenta: !!fl.aumenta,
				custo: Number.isNumeric(fl.custo) && fl.custo !== "" ? Number(fl.custo) : null,
				names: nomes,
				types: tipos
			}
		};
	}
	if (fl.durationScene) {
		out.duration = { ...(out.duration ?? {}), expiry: "sceneEnd", value: null, units: "rounds" };
	}
	out.flags = { ...out.flags, tormenta20: {} };
	return out;
}

function migrarListaEfeitos(efeitos, itemType, itemTipo) {
	if (!Array.isArray(efeitos) || !efeitos.length) return null;
	if (!efeitos.some((e) => e?.flags?.tormenta20?.onuse || e?.flags?.tormenta20?.durationScene)) return null;
	return efeitos.map((e) => converterEfeito(e, itemType, itemTipo));
}

export function ligarCompatV14() {
	if (game.release?.generation < 14) return;

	Hooks.on("preCreateItem", (item, data) => {
		try {
			const efeitos = data?.effects ?? item._source?.effects;
			const novos = migrarListaEfeitos(efeitos, item.type, item.system?.tipo);
			if (novos) item.updateSource({ effects: novos });
		} catch (err) {
			console.warn(`${MODULE_ID} | conversão de efeitos de item para v14 falhou`, err);
		}
	});

	Hooks.on("preCreateActor", (actor, data) => {
		try {
			const items = data?.items ?? actor._source?.items;
			if (!Array.isArray(items) || !items.length) return;
			let mudou = false;
			const novosItems = items.map((it) => {
				const novos = migrarListaEfeitos(it?.effects, it?.type, it?.system?.tipo);
				if (!novos) return it;
				mudou = true;
				return { ...it, effects: novos };
			});
			if (mudou) actor.updateSource({ items: novosItems });
		} catch (err) {
			console.warn(`${MODULE_ID} | conversão de efeitos de ator para v14 falhou`, err);
		}
	});

	console.log(`${MODULE_ID} | compatibilidade Foundry v14 ativa`);
}
