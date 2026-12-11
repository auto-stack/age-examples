# Signal Bastion

An original first-person training match in a coastal signal yard. Clear the active sentinel with three confirmed hits. Misses still consume charge, and the ion carbine recharges after the last shot.

Double-click `arena-fps-bot.exe` in this folder. The AGE window reads [game.json](game.json) on startup and uses the local Auto source and assets.

- Click and move the mouse to aim. Left click fires the ion ray. Right click launches a slower plasma bolt that travels through the arena and registers a physical hit.
- Move with WASD. Jump with Space. Follow the illuminated launch pad to reach the observation deck.
- Read the charge cells at lower left and the three hit indicators above the reticle. Press R to restart. Press Esc to release the pointer.

The collision proxies, arena, meshes and game logic are defined in [main.at](src/main.at). The eight-joint sentinel uses the original Patrol and Idle clips. Sound cues, textures and model are listed with their CC0 provenance in [showcase.json](showcase.json).
