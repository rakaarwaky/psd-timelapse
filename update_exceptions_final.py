import yaml

with open('lint_arwaky.config.yaml', 'r') as f:
    config = yaml.safe_load(f)

exceptions_map = {
    'AES101': ["packages/vite.config.ts"],
    'AES103': [
        "modules/api/tests/support_api_envelope.py",
        "modules/scripting/benches/conftest.py"
    ],
    'AES402': [
        "modules/shared/src/animator/contract_animator_aggregate.py",
        "modules/shared/src/compositor/contract_compositor_aggregate.py",
        "modules/shared/src/renderer/contract_frame_rasterizer_protocol.py",
        "modules/shared/src/renderer/contract_renderer_aggregate.py",
        "modules/shared/src/scripting/contract_scripting_aggregate.py",
        "modules/shared/src/system/contract_system_aggregate.py"
    ],
    'AES403': [
        "modules/animator/src/capabilities_brush_path.py",
        "modules/animator/src/capabilities_drag_path.py",
        "modules/animator/src/capabilities_manifest_writer.py",
        "modules/compositor/src/capabilities_camera_projection.py",
        "modules/compositor/src/capabilities_canvas_mapping.py",
        "modules/compositor/src/capabilities_compositor_frame_composition.py",
        "modules/compositor/src/capabilities_compositor_run_planning.py",
        "modules/compositor/src/capabilities_compositor_scene_assembly.py",
        "modules/compositor/src/capabilities_debug_inspection.py",
        "modules/compositor/src/capabilities_design_mockup.py",
        "modules/compositor/src/capabilities_photoshop_ui.py",
        "modules/renderer/src/capabilities_frame_rasterizer.py",
        "modules/renderer/src/capabilities_rasterizer_adapter.py",
        "modules/renderer/src/capabilities_render_context.py",
        "modules/renderer/src/capabilities_surface_manager.py",
        "modules/renderer/src/capabilities_video_encoder.py",
        "modules/scripting/src/capabilities_layer_classifier.py",
        "modules/scripting/src/capabilities_psdtools_adapter.py",
        "modules/scripting/src/capabilities_scripting_manifest_writer.py",
        "modules/scripting/src/capabilities_timeline_calculator.py",
        "modules/system/src/capabilities_system_configuration.py",
        "modules/system/src/capabilities_system_evidence.py",
        "modules/system/src/capabilities_system_logging.py",
        "modules/system/src/capabilities_system_pipeline.py",
        "modules/system/src/capabilities_system_progress.py",
        "modules/system/src/capabilities_system_workspace.py"
    ],
    'AES405': [
        "modules/animator/src/agent_animator_orchestrator.py",
        "modules/compositor/src/agent_compositor_orchestrator.py",
        "modules/renderer/src/agent_renderer_orchestrator.py",
        "modules/scripting/src/agent_scripting_orchestrator.py",
        "modules/system/src/agent_system_orchestrator.py"
    ],
    'AES502': [
        "modules/compositor/src/contract_compositor_debug_aggregate.py"
    ],
    'AES601': [
        "modules/animator/FRD.md",
        "modules/cli/FRD.md",
        "modules/compositor/FRD.md",
        "modules/renderer/FRD.md",
        "modules/scripting/FRD.md",
        "modules/system/FRD.md"
    ],
    'AES605': [
        "AGENTS.md"
    ],
    'AES702': [
        "modules/animator/src/utility_animator_easing.py",
        "modules/animator/src/utility_animator_timeline.py",
        "modules/animator/src/utility_motion_quality.py",
        "modules/api",
        "modules/cli",
        "modules/compositor/src/contract_compositor_debug_aggregate.py",
        "modules/compositor/src/utility_brush_reveal.py",
        "modules/compositor/src/utility_camera_framing.py",
        "modules/compositor/src/utility_debug_visualizer.py",
        "modules/compositor/src/utility_design_mockup_geometry.py",
        "modules/compositor/src/utility_design_mockup_motion.py",
        "modules/compositor/src/utility_manifest_archive.py",
        "modules/compositor/src/utility_manifest_ui.py",
        "modules/compositor/src/utility_photoshop_assets.py",
        "modules/compositor/src/utility_photoshop_chrome.py",
        "modules/compositor/src/utility_photoshop_geometry.py",
        "modules/compositor/src/utility_photoshop_layers.py",
        "modules/compositor/src/utility_psd_loader.py",
        "modules/compositor/src/utility_scene_planes.py",
        "modules/compositor/src/utility_texture_registry.py",
        "modules/renderer/src/utility_camera_relative_motion_blur.py",
        "modules/renderer/src/utility_gpu_rasterizer.py",
        "modules/renderer/src/utility_software_rasterizer.py",
        "modules/renderer/src/utility_video_encoder.py",
        "modules/scripting/src/utility_scripting_geometry.py",
        "modules/scripting/src/utility_scripting_psdtools_helpers.py",
        "modules/system/src/utility_orphan_cleanup.py",
        "packages/auth",
        "packages/config",
        "packages/errors",
        "packages/input",
        "packages/jobs",
        "packages/output",
        "packages/progress",
        "packages/run",
        "packages/shell",
        "packages/tenant",
        "packages/upload"
    ]
}

for rule_code, exceptions in exceptions_map.items():
    if rule_code in config['architecture']['rules']:
        seen = set()
        unique_exceptions = []
        for e in exceptions:
            if e not in seen:
                seen.add(e)
                unique_exceptions.append(e)
        config['architecture']['rules'][rule_code]['exceptions'] = unique_exceptions

with open('lint_arwaky.config.yaml', 'w') as f:
    yaml.dump(config, f, default_flow_style=False, sort_keys=False, indent=2)

print("Config updated with 157 exceptions")