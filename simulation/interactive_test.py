"""Run inside the existing Isaac Sim Script Editor; never launch another app."""
import asyncio
from pathlib import Path
import omni.kit.app
import omni.timeline
import omni.usd
from pxr import Usd
from cabinet_sim import prepare, exercise

_active_task = None

async def run(root_path="/Cabinet", report_path="cabinet_interactive_report.json"):
    context = omni.usd.get_context()
    stage = context.get_stage()
    timeline = omni.timeline.get_timeline_interface()
    if stage is None:
        raise RuntimeError("Open a cabinet USD first")
    if timeline.is_playing() or timeline.is_paused():
        raise RuntimeError("Stop the timeline before running the test")
    # Keep test drives and any added physics scene out of the source USD.
    with Usd.EditContext(stage, stage.GetSessionLayer()):
        joints, masses = prepare(stage, root_path)
    try:
        timeline.play()
        for _ in exercise(root_path, joints, masses, stage.GetRootLayer().identifier, report_path):
            await omni.kit.app.get_app().next_update_async()
            if context.get_stage() != stage or not timeline.is_playing():
                raise RuntimeError("Test interrupted by stage or timeline change")
    finally:
        if context.get_stage() == stage:
            timeline.stop()
    print("Interactive test finished. Test drive opinions remain in the session layer.")

def start(root_path="/Cabinet", report_path="cabinet_interactive_report.json"):
    global _active_task
    if _active_task is not None and not _active_task.done():
        raise RuntimeError("A cabinet test is already running")
    _active_task = asyncio.ensure_future(run(root_path, report_path))
    def finished(task):
        if not task.cancelled() and task.exception() is not None:
            print("Cabinet test failed:", repr(task.exception()))
    _active_task.add_done_callback(finished)
    return _active_task

def cancel():
    if _active_task is not None and not _active_task.done():
        _active_task.cancel()
