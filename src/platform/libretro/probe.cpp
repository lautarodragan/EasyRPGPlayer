/*
 * This file is part of EasyRPG Player.
 *
 * EasyRPG Player is free software: you can redistribute it and/or modify
 * it under the terms of the GNU General Public License as published by
 * the Free Software Foundation, either version 3 of the License, or
 * (at your option) any later version.
 *
 * EasyRPG Player is distributed in the hope that it will be useful,
 * but WITHOUT ANY WARRANTY; without even the implied warranty of
 * MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE. See the
 * GNU General Public License for more details.
 *
 * You should have received a copy of the GNU General Public License
 * along with EasyRPG Player. If not, see <http://www.gnu.org/licenses/>.
 */

// The probe: plain C functions, exported beside the libretro API, that read
// and write the running game's state from whatever loaded the core. They are
// to be called between two calls of retro_run, on the same thread, and once
// px_ready() says so. builds/libretro/probe/ has a driver in Python.

#include "../../player.h"
#include "../../main_data.h"
#include "../../game_switches.h"
#include "../../game_variables.h"
#include "../../game_party.h"
#include "../../game_player.h"
#include "../../game_actors.h"
#include "../../game_map.h"
#include "../../game_event.h"
#include "../../game_message.h"
#include "../../game_system.h"
#include "../../game_interpreter.h"
#include "../../game_interpreter_map.h"
#include "../../game_pictures.h"
#include "../../scene.h"
#include "../../transition.h"
#include "../../window_message.h"
#include "../../rand.h"
#include <string>
#define X extern "C" __attribute__((visibility("default")))
X int px_ready() { return Main_Data::game_switches && Main_Data::game_player && Scene::instance ? 1 : 0; }
// Scene::SceneType: 2 is the map.
X int px_scene() { return Scene::instance ? (int)Scene::instance->type : -1; }
X int px_switch(int n) { return Main_Data::game_switches->Get(n); }
X int px_var(int n) { return Main_Data::game_variables->Get(n); }
X void px_set_switch(int n, int v) { Main_Data::game_switches->Set(n, v); Game_Map::SetNeedRefresh(true); }
X void px_set_var(int n, int v) { Main_Data::game_variables->Set(n, v); Game_Map::SetNeedRefresh(true); }
X int px_map() { return Game_Map::GetMapId(); }
X int px_x() { return Main_Data::game_player->GetX(); }
X int px_y() { return Main_Data::game_player->GetY(); }
X int px_dir() { return Main_Data::game_player->GetDirection(); }
X int px_moving() { return Main_Data::game_player->IsMoving() || Main_Data::game_player->IsJumping(); }
// Why the player has no control, a bit each: 1 an event, 2 a message, 4 a
// transition, 8 a teleport to come, 16 a route forced on the hero.
X int px_busy() {
  int b = 0;
  if (Game_Map::GetInterpreter().IsRunning()) b |= 1;
  if (Game_Message::IsMessageActive()) b |= 2;
  if (Transition::instance().IsActive()) b |= 4;
  if (Main_Data::game_player->IsPendingTeleport()) b |= 8;
  if (Main_Data::game_player->IsMoveRouteOverwritten()) b |= 16;
  return b;
}
X void px_teleport(int m, int x, int y) { Main_Data::game_player->ReserveTeleport(m, x, y, -1, TeleportTarget::eParallelTeleport); }
X int px_party(int i) { auto a = Main_Data::game_party->GetActors(); return i < (int)a.size() ? a[i]->GetId() : 0; }
X int px_gold() { return Main_Data::game_party->GetGold(); }
X int px_item(int i) { return Main_Data::game_party->GetItemCount(i); }
X void px_add_item(int i, int n) { Main_Data::game_party->AddItem(i, n); }
X void px_add_actor(int i) { Main_Data::game_party->AddActor(i); }
X void px_remove_actor(int i) { Main_Data::game_party->RemoveActor(i); }
X void px_seed(int s) { Rand::SeedRandomNumberGenerator(s); }
X const char* px_bgm() { static std::string s; s = lcf::ToString(Main_Data::game_system->GetCurrentBGM().name); return s.c_str(); }
// Of an event, what: 0 x, 1 y, 2 its page, 3 whether it moves, 4 the index in
// its sheet, 5 its direction. -1 if there is none.
X int px_ev(int id, int what) {
  auto* e = Game_Map::GetEvent(id); if (!e) return -1;
  switch (what) { case 0: return e->GetX(); case 1: return e->GetY(); case 2: return e->GetActivePage() ? e->GetActivePage()->ID : 0;
   case 3: return e->IsMoving(); case 4: return e->GetSpriteIndex(); case 5: return e->GetDirection(); }
  return -1; }
X const char* px_ev_sprite(int id) { static std::string s; auto* e = Game_Map::GetEvent(id); s = e ? std::string(e->GetSpriteName()) : ""; return s.c_str(); }
X const char* px_hero_sprite() { static std::string s; s = std::string(Main_Data::game_player->GetSpriteName()) + ":" + std::to_string(Main_Data::game_player->GetSpriteIndex()); return s.c_str(); }
X const char* px_picture(int i) { static std::string s; auto* p = Main_Data::game_pictures->GetPicturePtr(i); s = p && p->Exists() ? std::string(p->data.name) : ""; return s.c_str(); }
// The choice the cursor is on, or below 0 with none open.
X int px_choice() {
  auto* w = Game_Message::GetWindow();
  if (!w || !Game_Message::IsMessageActive()) return -1;
  return static_cast<Window_Selectable*>(w)->GetIndex();
}
