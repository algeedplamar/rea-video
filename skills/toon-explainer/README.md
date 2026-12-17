# toon-explainer: 3D toon one-take explainer videos

**PT-BR** · [English below](#english)

Skill para agentes de IA (Claude Code, Codex e outros que leem `SKILL.md`). Ela produz vídeos verticais curtos de dicas no estilo "3D toon":
- uma casinha 3D em corte, com cores chapadas e contorno de tinta;
- **uma câmera contínua, sem cortes**, que orbita, atravessa portas, sobe para a vista de cima e entra no relógio;
- narração, legendas palavra a palavra com palavras-chave em amarelo, cartões de "jogo" e a piada do ◀◀ rebobinar.

## O que vem no pacote

| Pasta | Conteúdo |
|---|---|
| `SKILL.md` | O fluxo completo que o agente segue: roteiro, voz, mapa de batidas de câmera, cena no Blender, animação, render, legendas, som, montagem e checagens |
| `references/` | Especificação medida do formato, fórmula de roteiro, style bible (paleta, shader toon, linguagem de câmera), prompts para arte conceitual e um exemplo de 60 s |
| `scripts/toon_kit.py` | Kit Blender pronto: material cel, contorno Freestyle com traço de mão, piso com veio ondulado, tapetes, paredes com portas, móveis e objetos, câmera única |
| `scripts/toon_chars.py` | Personagens com esqueleto (rig) e malha lisa de uma peça: pessoa (3 cabelos, roupa configurável, poses, andar, boca) e gatos (6 pelagens, andar, eriçar e chiar, sentar) |
| `scripts/example_build.py` | Uma cena completa de 10 s em plano-sequência, para copiar e adaptar |
| `scripts/setup_blender.sh`, `check_blender.py` | Instala o Blender (obrigatório) e prova que ele renderiza o visual toon |
| `scripts/captions.py` | Gera as legendas (ASS) no estilo medido |
| `scripts/check_cuts.py` | Confere que o vídeo não tem cortes |
| `scripts/preview_export.py`, `preview_template.html` | Gera uma prévia interativa em HTML (abre no celular) da cena animada em ~10 s, para aprovar câmera e animação antes do render |
| `demo/` | O que a skill entrega: o vídeo de 10 s feito com `example_build.py` e quadros-chave |

## Requisitos

- **Blender (obrigatório; testado no 5.3).** `scripts/setup_blender.sh` usa o `blender` instalado, ou instala o módulo oficial `bpy` via pip. O módulo `bpy` 5.3 exige Python 3.13. Não precisa de placa de vídeo: o render é em Cycles na CPU.
- ffmpeg e `numpy`.
- Um TTS com marcação de tempo por palavra (ElevenLabs, Azure, Google ou Gemini). É opcional para animatic, obrigatório para o vídeo final.
- Fontes Poppins SemiBold e Lilita One (Google Fonts, gratuitas).

## Instalação

```bash
unzip toon-explainer-*.zip
mkdir -p ~/.claude/skills && cp -r toon-explainer ~/.claude/skills/     # Claude Code
bash ~/.claude/skills/toon-explainer/scripts/setup_blender.sh          # deve terminar com "toon test frame OK"
```

Depois, peça ao agente: *"Faça um vídeo 3D toon de 60 s sobre como apresentar um cachorro novo ao gato"*.

## Nível de entrega (veja `demo/`)

- Cenário 3D toon com perspectiva real, contorno de tinta, veio de madeira, móveis e objetos.
- Personagens com esqueleto e malha lisa, sem emendas: joelhos, cotovelos, coluna e cauda dobram como num modelo riggado. A pessoa tem cabeça grande, olhos de ponto, franja recortada, camiseta com barra, calça e tênis. Os gatos têm olhos amendoados com pupila em fenda, focinho e peito brancos, orelhas com parte interna rosa, tufos na bochecha e listras largas. Sombreamento suave em 3 tons, como na referência.
- Plano-sequência de verdade (o `check_cuts.py` dá 0 cortes), legendas e efeitos sonoros.
- Render na CPU: cerca de 6 s por quadro por processo em 720x1280; com 4 processos em paralelo (`--from`/`--to`), 10 s de vídeo saem em cerca de 15 min numa máquina de 4 núcleos.

Se quiser outro elenco, os personagens também podem ser trocados por modelos riggados próprios (.blend/.glb); o shader e o contorno do kit funcionam em qualquer malha.

---

## English

An agent skill (Claude Code, Codex, or any agent that reads `SKILL.md`). It makes short vertical how-to videos in a "3D toon" style:
- a cel-shaded 3D cut-away dollhouse;
- **one continuous camera with no cuts**;
- TTS voice-over, word-by-word captions with yellow keywords, game-UI cards and a ◀◀ rewind gag.

**Requires Blender** (tested on 5.3; installed by `scripts/setup_blender.sh`, where the pip `bpy` 5.3 module needs Python 3.13; CPU rendering, no GPU needed), plus ffmpeg.

To install, copy the `toon-explainer` folder into your agent's skills folder (for Claude Code: `~/.claude/skills/`) and run `scripts/setup_blender.sh`. `demo/` shows the quality the skill delivers out of the box.
