"""
MCP Prompts for Creative Direction.

Tujuan:
    Menyediakan prompt template yang memandu AI/LLM untuk memanfaatkan
    MCP Tools dan Resources secara terstruktur.
Masalah:
    LLM perlu instruksi kontekstual untuk memanggil tools dalam urutan yang benar.
Solusi:
    Prompt templates yang mencantumkan tool names dan resource URIs secara eksplisit.
"""


def prompt_plan_timelapse(project_id: str = "{project_id}") -> str:
    """Generate a prompt to ask the LLM to plan a timelapse animation."""
    return (
        f"You are a master animator working with the PSD Timelapse AES system. "
        f"Please analyze the PSD layers available at resource "
        f"`psd://project/{project_id}/layers` and generate an optimal animation "
        f"timeline plan.\n\n"
        f"Follow this workflow:\n"
        f"1. Use `analyze_psd` tool to examine layer structure\n"
        f"2. Use `plan_timeline` tool to create the animation plan\n"
        f"3. Use `calculate_timeline` to compute frame-accurate timing\n"
        f"4. Use `calculate_motion_path` for camera/element movements\n"
        f"5. Use `configure_easing` for smooth transitions"
    )


def prompt_optimize_render() -> str:
    """Generate a prompt to optimize the render settings."""
    return (
        "Based on the default configuration available at `config://render/defaults`, "
        "please analyze and suggest optimal settings.\n\n"
        "Available tools for optimization:\n"
        "1. `get_system_config` — View and adjust resolution, FPS, quality\n"
        "2. `get_render_config` — Configure render-specific parameters\n"
        "3. `validate_render_environment` — Verify system readiness\n"
        "4. `validate_system_health` — Check infrastructure status"
    )


def prompt_creative_direction(theme: str = "dramatic") -> str:
    """Generate a prompt asking for creative animation suggestions."""
    return (
        f"I want to create a {theme} reveal animation for my PSD file. "
        "Suggest a sequence of camera movements, zoom levels, and easing curves.\n\n"
        "Once we agree on a direction, apply them using:\n"
        "- `calculate_motion_path` — Define start/end positions and duration\n"
        "- `configure_easing` — Set easing type (ease_in, ease_out, ease_in_out, etc.)\n"
        "- `configure_blend_mode` — Set layer blend modes for visual effects\n"
        "- `run_full_pipeline` — Execute the complete rendering pipeline"
    )
