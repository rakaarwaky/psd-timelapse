# EffectCraft API — Full Command Reference for psd-timelapse

EffectCraft 0.26.0 exposes **766 commands** via `effectcraft-cli`. All commands are grouped by their prefix category below. psd-timelapse uses a subset of these through its EffectCraft adapter in `crates/compositor`, but this document lists the complete command set so any command can be invoked via `effectcraft-cli exec <command-id> [--params JSON]`.

---

## File Operations (`file.*`) — 66 commands

Project, import/export, save, and file management commands.

| Command | Description |
|---|---|
| `file.watchFolder.poll` | Poll watch folder for new files |
| `file.watchFolder` | Start watch folder monitoring |
| `file.useProxy` | Set proxy usage for footage |
| `file.uninstallScript` | Uninstall a script |
| `file.timelineFormats` | List timeline formats |
| `file.setProxyNone` | Clear proxy assignment |
| `file.setProxy` | Set proxy for footage |
| `file.scripts.list` | List installed scripts |
| `file.saveCopyAsXml` | Save copy as XML |
| `file.saveCopy` | Save copy of project |
| `file.saveAs` | Save project with new name |
| `file.save` | Save project |
| `file.runStartupScripts` | Run startup scripts |
| `file.runShutdownScripts` | Run shutdown scripts |
| `file.runScript` | Execute a script file |
| `file.revert` | Revert to last saved state |
| `file.revealInFinder` | Reveal project file in Finder |
| `file.replaceWithSolid` | Replace footage with solid |
| `file.replaceWithPrecomp` | Replace with pre-comp |
| `file.replaceWithPlaceholder` | Replace with placeholder |
| `file.replaceWithLayeredComp` | Replace with layered comp |
| `file.replaceFootage` | Replace footage item |
| `file.removeUnusedFootage` | Remove unused footage items |
| `file.rememberInterpretation` | Remember footage interpretation |
| `file.reloadFootage` | Reload footage from disk |
| `file.relinkFootage` | Relink footage |
| `file.reduceProject` | Reduce project size |
| `file.recoveryInfo` | Show recovery information |
| `file.projectSettings` | Open project settings |
| `file.openRecent` | Open recent project |
| `file.openDemoProject` | Open demo project |
| `file.open` | Open project |
| `file.newProject` | **Create new project** |
| `file.newFromTemplate` | Create project from template |
| `file.newCompFromSelection` | Create comp from selection |
| `file.interpretProxy` | Interpret proxy footage |
| `file.interpretFootage` | Interpret footage |
| `file.installScriptUIPanel` | Install script UI panel |
| `file.installScript` | Install script |
| `file.incrementAndSave` | Increment and save version |
| `file.importVanishingPoint` | Import Vanishing Point |
| `file.importTimeline` | Import timeline (Premiere Pro) |
| `file.importSolid` | Import solid |
| `file.importRecent` | Import recent file |
| `file.importProject` | Import project |
| `file.importPlaceholder` | Import placeholder |
| `file.importMultiple` | Import multiple files |
| `file.importLottie` | Import Lottie animation |
| `file.importAep` | Import AEP project |
| `file.import` | **Import files (Cmd+I)** — key for PSD import |
| `file.findMissing` | Find missing footage |
| `file.exportTimeline` | Export timeline |
| `file.exportLottie` | Export Lottie |
| `file.exportAep` | Export to AEP |
| `file.executeFile` | Execute external file |
| `file.cycleBitDepth` | Cycle project bit depth |
| `file.createProxy` | Create proxy for footage |
| `file.consolidateFootage` | Consolidate footage files |
| `file.collectFiles` | Collect project files |
| `file.closeProject` | Close project |
| `file.close` | Close current item |
| `file.clearRecentFootage` | Clear recent footage list |
| `file.clearRecent` | Clear recent files |
| `file.checkOutput` | Check output settings |
| `file.autoSave` | Toggle auto-save |
| `file.applyInterpretation` | Apply footage interpretation |

---

## Composition Management (`comp.*`) — 33 commands

| Command | Description |
|---|---|
| `comp.workAreaToSelection` | Set work area to selection |
| `comp.workArea` | Manage work area |
| `comp.vr.setView` | Set VR view |
| `comp.vr.extractCubemap` | Extract VR cubemap |
| `comp.vr.environments` | List VR environments |
| `comp.vr.createEnvironment` | Create VR environment |
| `comp.trimToWorkArea` | Trim comp to work area |
| `comp.settings` | Composition settings (Cmd+K) |
| `comp.setSwitch` | Set comp switch |
| `comp.setPosterTime` | Set poster time |
| `comp.scale` | Scale composition |
| `comp.savePreset` | Save comp preset |
| `comp.saveFrameAsPsd` | Save frame as PSD |
| `comp.saveFrameAsExr` | Save frame as EXR |
| `comp.saveFrameAs` | Save frame as image |
| `comp.revealInProject` | Reveal comp in project panel |
| `comp.responsiveTime` | Responsive time settings |
| `comp.renderer` | Set renderer (classic3D/advanced3D) |
| `comp.presets` | List comp presets |
| `comp.openInEssentialGraphics` | Open in Essential Graphics |
| `comp.open` | Open composition |
| `comp.new` | **New Composition (Cmd+N)** |
| `comp.miniFlowchart` | Show mini flowchart |
| `comp.info` | Show comp info |
| `comp.flowchart` | Show flowchart |
| `comp.deletePreset` | Delete comp preset |
| `comp.deleteAllMarkers` | Delete all markers |
| `comp.cropToRegionOfInterest` | Crop to region of interest |
| `comp.cropToLayerBounds` | Crop to layer bounds |
| `comp.copyFrame` | Copy frame |
| `comp.close` | Close composition |
| `comp.addMarker` | Add marker to comp |
| `comp.activateRecent` | Activate recent comp |

---

## Layer Operations (`layer.*`) — 124 commands

| Command | Description |
|---|---|
| `layer.updateMarkersFromSource` | Update markers from source |
| `layer.unprecompose` | Un-precompose layer |
| `layer.unlockAll` | Unlock all properties |
| `layer.tree` | Show layer tree |
| `layer.transform` | Transform layer |
| `layer.trackMatte` | Set track matte |
| `layer.timing` | Layer timing |
| `layer.timeStretch` | Time stretch |
| `layer.timeReverse` | Time reverse |
| `layer.style.toggle` | Toggle layer style |
| `layer.style.stroke` | Stroke style |
| `layer.style.showAll` | Show all styles |
| `layer.style.satin` | Satin style |
| `layer.style.removeAll` | Remove all styles |
| `layer.style.remove` | Remove style |
| `layer.style.outerGlow` | Outer Glow |
| `layer.style.options` | Style options |
| `layer.style.list` | List styles |
| `layer.style.innerShadow` | Inner Shadow |
| `layer.style.innerGlow` | Inner Glow |
| `layer.style.gradientOverlay` | Gradient Overlay |
| `layer.style.globalLight` | Global Light |
| `layer.style.dropShadow` | Drop Shadow |
| `layer.style.convertToEditable` | Convert to editable styles |
| `layer.style.colorOverlay` | Color Overlay |
| `layer.style.bevelEmboss` | Bevel and Emboss |
| `layer.style.add` | Add layer style |
| `layer.stretchOutToTime` | Stretch out to time |
| `layer.stretchInToTime` | Stretch in to time |
| `layer.slipForward` | Slip edit 1 frame later |
| `layer.slipBack` | Slip edit 1 frame earlier |
| `layer.slip` | Slip edit |
| `layer.showAllVideo` | Show all video layers |
| `layer.setTransform` | Set transform |
| `layer.setTrackMatte` | Set track matte |
| `layer.settings` | Layer settings |
| `layer.setText` | Edit text content |
| `layer.setSwitch` | Set layer switch |
| `layer.setParent` | Set parent layer |
| `layer.setMask` | Set mask |
| `layer.setComment` | Set layer comment |
| `layer.setBlendMode` | Set blending mode |
| `layer.sequence` | Sequence layers |
| `layer.selectPrevious` | Select previous layer |
| `layer.selectNext` | Select next layer |
| `layer.select` | Select layers |
| `layer.sceneEditDetection` | Scene edit detection |
| `layer.sampling` | Layer sampling |
| `layer.revealSource` | Reveal source |
| `layer.revealInFinder` | Reveal in Finder |
| `layer.revealExpressionErrors` | Reveal expression errors |
| `layer.replaceSource` | Replace layer source |
| `layer.rename` | Rename layer |
| `layer.quickSetAnchor` | Quick set anchor |
| `layer.quickOffset` | Quick offset |
| `layer.quality` | Layer quality |
| `layer.precompose` | Pre-compose layer |
| `layer.openSource` | Open source |
| `layer.openLayer` | Open layer |
| `layer.nudge` | Nudge layer |
| `layer.newText` | New text layer |
| `layer.newSolid` | New solid layer |
| `layer.newShape` | New shape layer |
| `layer.newPrimitive` | New primitive layer |
| `layer.newNull` | New null layer |
| `layer.newModel` | New model layer |
| `layer.newLight` | New light layer |
| `layer.newContentAwareFill` | New content-aware fill |
| `layer.newCamera` | New camera layer |
| `layer.newAdjustment` | New adjustment layer |
| `layer.new3dPrimitive` | New 3D primitive |
| `layer.moveOutToEnd` | Move to end of comp |
| `layer.moveLater10` | Move 10 frames later |
| `layer.moveLater` | Move later |
| `layer.moveInToStart` | Move to start of comp |
| `layer.moveEarlier10` | Move 10 frames earlier |
| `layer.moveEarlier` | Move earlier |
| `layer.mask.unlockAll` | Unlock all masks |
| `layer.mask.shape` | Mask shape |
| `layer.mask.set` | Set mask |
| `layer.mask.selectPrevious` | Select previous mask |
| `layer.mask.selectNext` | Select next mask |
| `layer.mask.reset` | Reset mask |
| `layer.mask.removeAll` | Remove all masks |
| `layer.mask.remove` | Remove mask |
| `layer.mask.motionBlur` | Mask motion blur |
| `layer.mask.mode` | Mask mode |
| `layer.mask.lockOthers` | Lock other masks |
| `layer.mask.lock` | Lock mask |
| `layer.mask.invert` | Invert mask |
| `layer.mask.hideLocked` | Hide locked masks |
| `layer.mask.featherFalloff` | Mask feather falloff |
| `layer.markersLock` | Lock markers |
| `layer.lightSettings` | Light settings |
| `layer.hideOtherVideo` | Hide other video |
| `layer.freezeOnLastFrame` | Freeze on last frame |
| `layer.freezeFrame` | Freeze frame |
| `layer.frameBlending` | Frame blending |
| `layer.extendSelectionPrevious` | Extend selection previous |
| `layer.extendSelectionNext` | Extend selection next |
| `layer.expressions` | Layer expressions |
| `layer.environment` | Layer environment |
| `layer.enableTimeRemap` | Enable time remap |
| `layer.enablePerChar3D` | Enable per-character 3D |
| `layer.distribute` | Distribute layers |
| `layer.deleteAllMarkers` | Delete all markers |
| `layer.create` | Create layer |
| `layer.channels` | Layer channels |
| `layer.centerAnchor` | Center anchor |
| `layer.castsShadows` | Casts shadows |
| `layer.cameraSettings` | Camera settings |
| `layer.autoTrace` | Auto trace |
| `layer.autoOrient` | Auto-orient |
| `layer.arrange` | Arrange layers |
| `layer.applyTextPreset` | Apply text preset |
| `layer.alignVideoToData` | Align video to data |
| `layer.align` | Align layers |
| `layer.addTextSelector` | Add text selector |
| `layer.addTextAnimatorProperty` | Add text animator property |
| `layer.addTextAnimator` | Add text animator |
| `layer.addShapeItem` | Add shape item |
| `layer.addMask` | Add mask |
| `layer.addMarker` | Add marker |
| `layer.addItem` | Add item |

---

## Property Operations (`prop.*`) — 18 commands

| Command | Description |
|---|---|
| `prop.toggleKey` | Toggle key |
| `prop.toggleAnimation` | **Toggle animation (keyframe)** |
| `prop.setGroupEnabled` | Set group enabled |
| `prop.setExpression` | Set expression |
| `prop.set` | **Set property value** |
| `prop.separateDimensions` | Separate dimensions |
| `prop.select` | Select property |
| `prop.reset` | Reset property |
| `prop.renameGroup` | Rename group |
| `prop.removeGroup` | Remove group |
| `prop.pickWhip` | Pick whip |
| `prop.get` | Get property value |
| `prop.editGradient` | Edit gradient |
| `prop.duplicateGroup` | Duplicate group |
| `prop.deselect` | Deselect |
| `prop.convertExpressionToKeyframes` | Convert expression to keyframes |
| `prop.addKey` | **Add keyframe** |

---

## Keyframe Operations (`keys.*`) — 37 commands

| Command | Description |
|---|---|
| `keys.wiggle` | Wiggle keyframes |
| `keys.velocity` | Set velocity |
| `keys.transform` | Transform keyframes |
| `keys.toggleTransform` | Toggle transform |
| `keys.toggleHold` | Toggle hold keyframe |
| `keys.timeReverse` | Time reverse keyframes |
| `keys.smooth` | Smooth keyframes |
| `keys.setSpatialTangents` | Set spatial tangents |
| `keys.setMuted` | Mute keyframes |
| `keys.setLabel` | Set keyframe label |
| `keys.setEase` | Set ease |
| `keys.set` | Set keyframe |
| `keys.selectPrevious` | Select previous keyframe |
| `keys.selectLabelGroup` | Select label group |
| `keys.selectFollowing` | Select following |
| `keys.selectEqual` | Select equal |
| `keys.selectAll` | Select all keyframes |
| `keys.select` | Select keyframes |
| `keys.rpfCameraImport` | RPF camera import |
| `keys.quickOffset` | Quick offset |
| `keys.paste` | Paste keyframes |
| `keys.nudgeForward10` | Nudge forward 10 |
| `keys.nudgeForward` | Nudge forward |
| `keys.nudgeBackward10` | Nudge backward 10 |
| `keys.nudgeBackward` | Nudge backward |
| `keys.nudge` | Nudge keyframes |
| `keys.move` | Move keyframes |
| `keys.interpolation` | Set interpolation |
| `keys.info` | Keyframe info |
| `keys.exponentialScale` | Exponential scale |
| `keys.easyEaseOut` | Easy ease out |
| `keys.easyEaseIn` | Easy ease in |
| `keys.easyEase` | Easy ease |
| `keys.deselectAll` | Deselect all |
| `keys.delete` | Delete keyframes |
| `keys.copy` | Copy keyframes |
| `keys.audioToKeyframes` | Audio to keyframes |

---

## Render Queue (`renderQueue.*`) — 20 commands

| Command | Description |
|---|---|
| `renderQueue.templates` | Render queue templates |
| `renderQueue.stop` | Stop render |
| `renderQueue.setTemplateDefault` | Set default template |
| `renderQueue.setRenderSettings` | Set render settings |
| `renderQueue.setRender` | Set render flag |
| `renderQueue.setOverflowFolders` | Set overflow folders |
| `renderQueue.setOutputModule` | Set output module |
| `renderQueue.setOutput` | Set output path |
| `renderQueue.setNotify` | Set notification |
| `renderQueue.setLog` | Set log |
| `renderQueue.saveTemplate` | Save template |
| `renderQueue.render` | **Render queue** |
| `renderQueue.remove` | Remove queue item |
| `renderQueue.move` | Move queue item |
| `renderQueue.list` | List queue items |
| `renderQueue.formats` | List output formats |
| `renderQueue.duplicate` | Duplicate queue item |
| `renderQueue.deleteTemplate` | Delete template |
| `renderQueue.applyTemplate` | Apply template |
| `renderQueue.add` | Add to render queue |

---

## Render Operations (`render.*`) — 4 commands

| Command | Description |
|---|---|
| `render.saveCurrentPreview` | Save current preview |
| `render.preRender` | Pre-render |
| `render.backend` | Set render backend (gpu|cpu) |
| `render.addOutputModule` | Add output module |

---

## Effect Operations (`effect.*`) — 25 commands

| Command | Description |
|---|---|
| `effect.warning` | Effect warning |
| `effect.toggle` | Toggle effect |
| `effect.swapTintColors` | Swap tint colors |
| `effect.setLabel` | Set effect label |
| `effect.reset` | Reset effect |
| `effect.reorder` | Reorder effects |
| `effect.removeAll` | Remove all effects |
| `effect.remove` | Remove effect |
| `effect.plugins.load` | Load plugin |
| `effect.plugins.list` | List plugins |
| `effect.plugins.install` | Install plugin |
| `effect.pickCryptomatte` | Pick cryptomatte |
| `effect.pickColor` | Pick color |
| `effect.paste` | Paste effect |
| `effect.manage` | Manage effect |
| `effect.list` | List effects |
| `effect.helpers.scan` | Scan helpers |
| `effect.helpers.load` | Load helpers |
| `effect.helpers.list` | List helpers |
| `effect.editDropdown` | Edit dropdown |
| `effect.duplicate` | Duplicate effect |
| `effect.cryptomatteAt` | Cryptomatte at |
| `effect.copy` | Copy effect |
| `effect.applyLast` | Apply last effect |
| `effect.apply` | Apply effect |

---

## Camera Operations (`camera.*`) — 20 commands

| Command | Description |
|---|---|
| `camera.stereoRig` | Stereo rig |
| `camera.solveStatus` | Solve status |
| `camera.setGroundPlane` | Set ground plane |
| `camera.setFocusToLayer` | Focus to layer |
| `camera.selectPoints` | Select points |
| `camera.points` | Camera points |
| `camera.pan` | Pan camera |
| `camera.orbitNull` | Orbit null |
| `camera.orbit` | Orbit camera |
| `camera.linkFocusToPoi` | Link focus to POI |
| `camera.linkFocusToLayer` | Link focus to layer |
| `camera.fromView` | From view |
| `camera.fromModel` | From model |
| `camera.exportBlender` | Export Blender |
| `camera.dolly` | Dolly camera |
| `camera.deletePoints` | Delete points |
| `camera.createFromSolve` | Create from solve |
| `camera.create` | **Create camera** |
| `camera.cancel` | Cancel camera |
| `camera.analyze` | Analyze camera |

---

## Mask Operations (`mask.*`) — 18 commands

| Command | Description |
|---|---|
| `mask.setVertex` | Set mask vertex |
| `mask.setRoundness` | Set mask roundness |
| `mask.setClosed` | Set mask closed |
| `mask.selectVertices` | Select vertices |
| `mask.removeAll` | Remove all masks |
| `mask.remove` | Remove mask |
| `mask.new` | New mask |
| `mask.moveVertices` | Move vertices |
| `mask.interpolationOptions` | Interpolation options |
| `mask.interpolate` | Interpolate |
| `mask.insertVertex` | Insert vertex |
| `mask.featherPoint.set` | Set feather point |
| `mask.featherPoint.remove` | Remove feather point |
| `mask.featherPoint.list` | List feather points |
| `mask.featherPoint.add` | Add feather point |
| `mask.deleteVertices` | Delete vertices |
| `mask.convertVertex` | Convert vertex |
| `mask.addVertex` | Add vertex |

---

## Track Operations (`track.*`) — 22 commands

| Command | Description |
|---|---|
| `track.warpStabilizer` | Warp stabilizer |
| `track.stop` | Stop tracking |
| `track.status` | Tracking status |
| `track.stabilize` | Stabilize |
| `track.setType` | Set track type |
| `track.setTarget` | Set target |
| `track.setPoint` | Set point |
| `track.select` | Select track |
| `track.reset` | Reset track |
| `track.property` | Track property |
| `track.optionsDialog` | Options dialog |
| `track.options` | Track options |
| `track.new` | New track |
| `track.motion` | Motion tracking |
| `track.maskMethod` | Mask method |
| `track.mask` | Mask tracking |
| `track.extractFaceMeasurements` | Extract face measurements |
| `track.editTargetDialog` | Edit target dialog |
| `track.delete` | Delete track |
| `track.camera` | Camera tracking |
| `track.apply` | Apply track |
| `track.analyze` | Analyze track |

---

## Text Operations (`text.*`) — 14 commands

| Command | Description |
|---|---|
| `text.setSelection` | Set text selection |
| `text.removeAllAnimators` | Remove all animators |
| `text.presets` | Text presets |
| `text.moveCaret` | Move caret |
| `text.insert` | Insert text |
| `text.fonts` | List fonts |
| `text.fontFeatures` | Font features |
| `text.endEdit` | End text edit |
| `text.edit` | Edit text |
| `text.deleteSurrounding` | Delete surrounding |
| `text.delete` | Delete text |
| `text.animatorProperties` | Animator properties |
| `text.animatorFontAxes` | Animator font axes |
| `text.addSelector` | Add selector |

---

## Edit Operations (`edit.*`) — 27 commands

| Command | Description |
|---|---|
| `edit.undo` | Undo |
| `edit.splitLayer` | Split layer |
| `edit.selectLabelGroup` | Select label group |
| `edit.selectAll` | Select all |
| `edit.redo` | Redo |
| `edit.purgeUndo` | Purge undo |
| `edit.purge` | Purge |
| `edit.pasteTextMatchFormatting` | Paste with formatting |
| `edit.pasteTextFormattingOnly` | Paste text only |
| `edit.pasteSvg` | Paste SVG |
| `edit.pasteReversedKeyframes` | Paste reversed keyframes |
| `edit.paste` | Paste |
| `edit.liftWorkArea` | Lift work area |
| `edit.label` | Label |
| `edit.history.list` | History list |
| `edit.history.goto` | Go to history state |
| `edit.history` | History |
| `edit.extractWorkArea` | Extract work area |
| `edit.editOriginal` | Edit original |
| `edit.duplicate` | Duplicate |
| `edit.deselectAll` | Deselect all |
| `edit.cut` | Cut |
| `edit.copyWithRelativePropertyLinks` | Copy relative links |
| `edit.copyWithPropertyLinks` | Copy property links |
| `edit.copyExpressionOnly` | Copy expression only |
| `edit.copy` | Copy |
| `edit.clear` | Clear |

---

## View Operations (`view.*`) — 78 commands

| Command | Description |
|---|---|
| `view.zoomOut` | Zoom out |
| `view.zoomIn` | Zoom in |
| `view.takeSnapshot` | Take snapshot |
| `view.splitLockedViewer` | Split locked viewer |
| `view.snapToGuides` | Snap to guides |
| `view.snapToGrid` | Snap to grid |
| `view.snappingOptions` | Snapping options |
| `view.snapping` | Snapping |
| `view.simulateOutput` | Simulate output |
| `view.showSnapshot` | Show snapshot |
| `view.shareViewOptions` | Share view options |
| `view.setRegionOfInterest` | Set region of interest |
| `view.setPaneView` | Set pane view |
| `view.set3DViewCamera` | Set 3D view camera |
| `view.set3DView` | Set 3D view |
| `view.rulers` | Rulers |
| `view.res.third` | Resolution third |
| `view.res.quarter` | Resolution quarter |
| `view.res.half` | Resolution half |
| `view.res.full` | Resolution full |
| `view.resetExposure` | Reset exposure |
| `view.reset3DView` | Reset 3D view |
| `view.res.custom` | Resolution custom |
| `view.res.auto` | Resolution auto |
| `view.removeGuide` | Remove guide |
| `view.panelBackground` | Panel background |
| `view.options` | View options |
| `view.newViewer` | New viewer |
| `view.moveGuide` | Move guide |
| `view.lookAtSelected` | Look at selected |
| `view.lookAtAll` | Look at all |
| `view.lockGuides` | Lock guides |
| `view.layout` | Layout |
| `view.layerControls` | Layer controls |
| `view.importGuides` | Import guides |
| `view.guides` | Guides |
| `view.grid` | Grid |
| `view.get3D` | Get 3D |
| `view.fullScreen` | Full screen |
| `view.fastPreviews.wireframe` | Wireframe preview |
| `view.fastPreviews.off` | Preview off |
| `view.fastPreviews.fastDraft` | Fast draft preview |
| `view.fastPreviews.draft` | Draft preview |
| `view.fastPreviews.adaptive` | Adaptive preview |
| `view.fastPreviewMode` | Fast preview mode |
| `view.extendedViewer` | Extended viewer |
| `view.exposure` | Exposure |
| `view.exportGuides` | Export guides |
| `view.displayColorManagement` | Display color management |
| `view.displayColor` | Display color |
| `view.customRgb` | Custom RGB |
| `view.convertGuides` | Convert guides |
| `view.closeLockedViewer` | Close locked viewer |
| `view.clearGuides` | Clear guides |
| `view.channel.rgbStraight` | RGB straight channel |
| `view.channel.redColorized` | Red colorized channel |
| `view.channel.red` | Red channel |
| `view.channel.greenColorized` | Green colorized channel |
| `view.channel.green` | Green channel |
| `view.channel.blueColorized` | Blue colorized channel |
| `view.channel.blue` | Blue channel |
| `view.channel.alpha` | Alpha channel |
| `view.channel` | Channel |
| `view.assign3dShortcut` | Assign 3D shortcut |
| `view.addPercentGuide` | Add percent guide |
| `view.addGuide` | Add guide |
| `view.3d.top` | 3D top view |
| `view.3d.right` | 3D right view |
| `view.3d.left` | 3D left view |
| `view.3d.last` | 3D last view |
| `view.3d.front` | 3D front view |
| `view.3d.default` | 3D default view |
| `view.3d.custom3` | 3D custom 3 |
| `view.3d.custom2` | 3D custom 2 |
| `view.3d.custom1` | 3D custom 1 |
| `view.3d.bottom` | 3D bottom view |
| `view.3d.back` | 3D back view |
| `view.3d.activeCamera` | 3D active camera |

---

## Paint Operations (`paint.*`) — 6 commands

| Command | Description |
|---|---|
| `paint.stroke` | Paint stroke |
| `paint.setCloneSource` | Set clone source |
| `paint.removeStroke` | Remove stroke |
| `paint.presets` | Paint presets |
| `paint.options` | Paint options |
| `paint.brushPreset` | Brush preset |

---

## Roto Brush (`roto.*`) — 14 commands

| Command | Description |
|---|---|
| `roto.unfreeze` | Unfreeze roto |
| `roto.stroke` | Roto stroke |
| `roto.status` | Roto status |
| `roto.span` | Roto span |
| `roto.propagate` | Propagate roto |
| `roto.options` | Roto options |
| `roto.model.select` | Select roto model |
| `roto.models` | List roto models |
| `roto.model.remove` | Remove roto model |
| `roto.model.install` | Install roto model |
| `roto.model.download` | Download roto model |
| `roto.freeze` | Freeze roto |
| `roto.clearStrokes` | Clear roto strokes |
| `roto.cancel` | Cancel roto |

---

## Library (`library.*`) — 8 commands

| Command | Description |
|---|---|
| `library.update` | Update plugins |
| `library.uninstall` | Uninstall plugin |
| `library.refresh` | Refresh catalog |
| `library.preview` | Preview plugin |
| `library.missing` | Missing effects |
| `library.loadInstalled` | Load installed plugins |
| `library.list` | List plugins |
| `library.install` | Install plugin |

---

## Miscellaneous Categories

| Category | Commands | Key items |
|---|---|---|
| `app.*` | 11 | app.quit, app.settings, app.gpuInfo, app.capabilities, app.about |
| `command.*` | 2 | command.list, command.describe |
| `engine.*` | 1 | engine.batch |
| `essential.*` | 17 | essential.list, essential.addProperty, essential.remove |
| `item.*` | 1 | item.metadata |
| `jobs.*` | 3 | jobs.list, jobs.wait, jobs.cancel |
| `learn.*` | 5 | learn.start, learn.stop, learn.list, learn.state |
| `light.*` | 3 | light.fromModel, light.environmentBackground, light.controlWithCamera |
| `marker.*` | 4 | markers.list, markers.set, markers.delete |
| `material.*` | 4 | material.set, material.reset, material.duplicateAssign |
| `mediaBrowser.*` | 6 | mediaBrowser.list, mediaBrowser.import |
| `motion.*` | 1 | motion.sketch |
| `objectMatte.*` | 5 | objectMatte.apply, objectMatte.propagate, objectMatte.freeze |
| `path.*` | 6 | path.groupShapes, path.freeTransform |
| `paths.*` | 3 | paths.tracePath, paths.pointsFollowNulls |
| `prefs.*` | 4 | prefs.get, prefs.set, prefs.reset, prefs.pages |
| `script.*` | 4 | script.run, script.settings.get |
| `scriptui.*` | 8 | scriptui.list, scriptui.get, scriptui.click |
| `shape.*` | 8 | shape.newShape, shape.newPath, shape.stroke.wave |
| `shortcuts.*` | 6 | shortcuts.list, shortcuts.set |
| `storage.*` | 3 | storage.info, storage.persist |
| `templates.*` | 5 | templates.list, templates.create |
| `time.*` | 10 | time.set, time.nextFrame, time.previousFrame |
| `track.*` | 22 | listed above |
| `warp.*` | 3 | warp.analyze, warp.cancel |
| `window.*` | 10 | window.panel, window.saveWorkspace |
| `help.*` | 11 | help.docs, help.github |
| `puppet.*` | 9 | puppet.addPin, puppet.movePin |
| `contentFill.*` | 2 | contentFill.generate, contentFill.set |
| `expr.*` | 2 | expr.errors, expr.languageMenu |
| `face.*` | 5 | face.model.download, face.model.install |
| `objectsMatte.*` | included above |
| `others` | ~10 | journal.export, playback.*, project.*, props.* etc |

---

## Key Parameters (CLI-level)

| Flag | Description |
|---|---|
| `--project <file.ecproj>` | Target project file |
| `--empty` | Start empty (no persistence across separate runs) |
| `--demo` | Load demo project |
| `--headless` | Run headless |
| `--gpu` | Use GPU compositor |
| `--json` | Output JSON |
| `--bridge PORT` | Drive desktop EffectCraft on PORT |
| `--save` / `--save-as` | Persist project after mutations |
| `--automation-read-root DIR` | Confine read access |
| `--automation-write-root DIR` | Confine write access |
| `--comp <id>` | Target composition ID |
| `--out <path>` | Output file path |
| `--format h264` | Output format |
| `--start` / `--end` | Frame range |
| `--fps` | Frames per second |

---

## How psd-timelapse Uses EffectCraft

psd-timelapse's compositor crate (`crates/compositor`) integrates EffectCraft through these primary commands:

1. **Project setup** — `file.newProject`, `file.save`, `comp.new`, `comp.settings`
2. **PSD import** — `file.import` with `importAs: compositionLayerSizes` (imports each PSD layer as a separate footage item)
3. **Layer switching** — `layer.setSwitch` (video, solo, collapse, quality, motionBlur, threeD, etc.)
4. **Blend modes** — `layer.setBlendMode` (Normal|Multiply|Screen|…)
5. **Keyframes** — `prop.toggleAnimation`, `prop.addKey`, `keys.move`, `keys.interpolation`, `keys.ease`, etc.
6. **Camera** — `comp.addCamera`, `camera.create`, camera keyframe commands
7. **Rendering** — `renderQueue.render`, `render.backend`, `effectcraft-cli render --comp <id> --out <path> --format h264 --fps 30 --gpu`

### Example CLI flow for psd-timelapse

```bash
# 1. Create new project
effectcraft-cli file.newProject --name "Hodie1" --width 1080 --height 1920 --frameRate 30 --duration 10.0 --save

# 2. Import PSD as composition (each layer = separate footage item)
effectcraft-cli file.import --paths /home/raka/Downloads/Hodie1-refinedv3.psd --importAs compositionLayerSizes --save

# 3. Set layer properties
effectcraft-cli props Hodie1 Layer1 transform/position --time 0 --value '[100,360]'
effectcraft-cli props Hodie1 Layer1 transform/rotation --time 0 --value 0

# 4. Add keyframes
effectcraft-cli exec prop.addKey '{"comp":"Hodie1","layer":"Layer1","path":"transform.position","time":0,"value":[100,360]}'

# 5. Render
effectcraft-cli render --comp Hodie1 --out render.mp4 --format h264 --fps 30 --gpu
```

---

**Total commands documented: 766** (matching `effectcraft-cli info`: 766 commands, 308 effects). Commands can be invoked via `effectcraft-cli exec <command-id> '{"key":"value"}' --project <file.ecproj> --save`.