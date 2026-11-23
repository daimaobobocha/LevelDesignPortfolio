"""Run from the UE editor Python console. Exercises saved Blueprints in PIE only.
Never saves the test player's teleports or modifies the authored level.
"""
import json
import time
import traceback
from pathlib import Path
import unreal

_result = {"checks": []}
_state = {"stage": 0, "start": time.monotonic()}
_report = Path(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_saved_dir())) / "MapAuthoring/map_pie_results.json"
_editor = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
_auto_run = 'MapCoreAutoTest' in unreal.SystemLibrary.get_command_line()
if _auto_run: unreal.EditorPythonScripting.set_keep_python_script_alive(True)

def check(name, value):
    _result["checks"].append({"name": name, "passed": bool(value)})
    if not value:
        raise AssertionError(name)

def finish():
    unreal.unregister_slate_post_tick_callback(_handle)
    _editor.editor_request_end_play()
    _report.write_text(json.dumps(_result, indent=2), encoding="utf-8")
    unreal.log("MAP_PIE_RESULT " + json.dumps(_result))
    if _auto_run:
        unreal.EditorPythonScripting.set_keep_python_script_alive(False)
        unreal.SystemLibrary.quit_editor()

def tick(dt):
    try:
        stage = _state["stage"]
        world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
        if stage == 0:
            if not world or not unreal.GameplayStatics.get_player_character(world, 0):
                if time.monotonic() - _state["start"] > 45:
                    raise RuntimeError("PIE player was not ready within 45 seconds")
                return
            pc = unreal.GameplayStatics.get_player_controller(world, 0)
            menus = unreal.GameplayStatics.get_all_actors_of_class(world, unreal.load_class(None, "/Game/UI/Menu/BP_MenuInput.BP_MenuInput_C"))
            if menus:
                menus[0].get_editor_property("MenuWidget").call_method("ResumeGame")
            player = unreal.GameplayStatics.get_player_character(world, 0)
            cls = unreal.load_class(None, "/Game/UI/Map/BP_FullMapInput.BP_FullMapInput_C")
            actors = unreal.GameplayStatics.get_all_actors_of_class(world, cls)
            check("Exactly one map input actor in the main level", len(actors) == 1)
            actor = actors[0]
            check("Existing player Blueprint parent preserved", player.get_class().get_name() == "BP_ShooterCharacter_C")
            actor.call_method("ToggleMap")
            widget = actor.get_editor_property("MapWidget")
            check("Map creates a visible widget", widget is not None and widget.is_in_viewport())
            check("Opening map pauses game", unreal.GameplayStatics.is_game_paused(world))
            check("Opening map shows cursor", pc.get_editor_property("show_mouse_cursor"))
            check("Map is focusable for closing while paused", widget.get_editor_property("is_focusable"))
            # Deterministic locations on each floor; change PIE instances only.
            half = player.get_component_by_class(unreal.CapsuleComponent).get_scaled_capsule_half_height()
            player.set_actor_location(unreal.Vector(440, 1180, 200 + half), False, True)
            widget.call_method("RefreshMap")
            switch = widget.get_editor_property("FloorSwitcher")
            marker = widget.get_editor_property("PlayerMarker")
            check("First floor auto-selected", switch.get_active_widget_index() == 0)
            xy = marker.get_editor_property("render_transform").translation
            check("World position maps to correct image coordinates", abs(xy.x - 434.4) < .01 and abs(xy.y - 148.8) < .01)
            check("Player marker shown on own floor", marker.get_visibility() == unreal.SlateVisibility.HIT_TEST_INVISIBLE)
            widget.call_method("ShowSecondFloor")
            check("Manual second-floor selection", switch.get_active_widget_index() == 1)
            check("Marker hidden on another floor", marker.get_visibility() == unreal.SlateVisibility.HIDDEN)
            player.set_actor_location(unreal.Vector(440, 1180, 500 + half), False, True)
            widget.call_method("RefreshMap")
            check("Second floor auto-selected from feet height", switch.get_active_widget_index() == 1)
            check("Marker shown on second floor", marker.get_visibility() == unreal.SlateVisibility.HIT_TEST_INVISIBLE)
            widget.call_method("ShowFirstFloor")
            check("Second-floor player hidden when viewing first floor", marker.get_visibility() == unreal.SlateVisibility.HIDDEN)
            _state.update(stage=1, world=world, pc=pc, actor=actor, widget=widget,
                          game_time=unreal.GameplayStatics.get_time_seconds(world), wall_time=time.monotonic())
        elif stage == 1 and time.monotonic() - _state["wall_time"] > .4:
            check("Game time stays frozen while map is open", abs(unreal.GameplayStatics.get_time_seconds(world) - _state["game_time"]) < .001)
            _state["widget"].call_method("CloseMap")
            check("Close removes map", not _state["widget"].is_in_viewport())
            check("Close unpauses game", not unreal.GameplayStatics.is_game_paused(world))
            check("Close hides cursor", not _state["pc"].get_editor_property("show_mouse_cursor"))
            _state.update(stage=2, game_time=unreal.GameplayStatics.get_time_seconds(world), wall_time=time.monotonic())
        elif stage == 2 and time.monotonic() - _state["wall_time"] > .4:
            check("Game time resumes after closing", unreal.GameplayStatics.get_time_seconds(world) > _state["game_time"])
            actor = _state["actor"]
            actor.call_method("ToggleMap")
            check("Map can reopen", actor.get_editor_property("MapWidget").is_in_viewport())
            actor.call_method("ToggleMap")
            check("Toggle closes an already open map", not unreal.GameplayStatics.is_game_paused(world))
            unreal.GameplayStatics.set_game_paused(world, True)
            actor.call_method("ToggleMap")
            check("Map does not override another pause", unreal.GameplayStatics.is_game_paused(world) and not actor.get_editor_property("MapWidget").is_in_viewport())
            unreal.GameplayStatics.set_game_paused(world, False)
            _result["passed"] = True
            finish()
    except Exception:
        _result["passed"] = False
        _result["error"] = traceback.format_exc()
        finish()

_handle = unreal.register_slate_post_tick_callback(tick)
if not _editor.is_in_play_in_editor():
    _editor.editor_request_begin_play()
