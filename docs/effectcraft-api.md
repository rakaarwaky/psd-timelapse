# EffectCraft API — Full Command Reference for psd-timelapse

EffectCraft 0.26.0 exposes **766 commands** via `effectcraft-cli`. All commands are grouped by their prefix category below. psd-timelapse uses a subset of these through its EffectCraft adapter in `crates/compositor`, but this document lists the complete command set so any command can be invoked via `effectcraft-cli exec <command-id> [--params JSON]`.

---

## File Operations (`file.*`) — 66 commands

Project, import/export, save, and file management commands.


| Command                       | Description                                   |
| ----------------------------- | --------------------------------------------- |
| `file.watchFolder.poll`       | Poll watch folder for new files               |
| `file.watchFolder`            | Start watch folder monitoring                 |
| `file.useProxy`               | Set proxy usage for footage                   |
| `file.uninstallScript`        | Uninstall a script                            |
| `file.timelineFormats`        | List timeline formats                         |
| `file.setProxyNone`           | Clear proxy assignment                        |
| `file.setProxy`               | Set proxy for footage                         |
| `file.scripts.list`           | List installed scripts                        |
| `file.saveCopyAsXml`          | Save copy as XML                              |
| `file.saveCopy`               | Save copy of project                          |
| `file.saveAs`                 | Save project with new name                    |
| `file.save`                   | Save project                                  |
| `file.runStartupScripts`      | Run startup scripts                           |
| `file.runShutdownScripts`     | Run shutdown scripts                          |
| `file.runScript`              | Execute a script file                         |
| `file.revert`                 | Revert to last saved state                    |
| `file.revealInFinder`         | Reveal project file in Finder                 |
| `file.replaceWithSolid`       | Replace footage with solid                    |
| `file.replaceWithPrecomp`     | Replace with pre-comp                         |
| `file.replaceWithPlaceholder` | Replace with placeholder                      |
| `file.replaceWithLayeredComp` | Replace with layered comp                     |
| `file.replaceFootage`         | Replace footage item                          |
| `file.removeUnusedFootage`    | Remove unused footage items                   |
| `file.rememberInterpretation` | Remember footage interpretation               |
| `file.reloadFootage`          | Reload footage from disk                      |
| `file.relinkFootage`          | Relink footage                                |
| `file.reduceProject`          | Reduce project size                           |
| `file.recoveryInfo`           | Show recovery information                     |
| `file.projectSettings`        | Open project settings                         |
| `file.openRecent`             | Open recent project                           |
| `file.openDemoProject`        | Open demo project                             |
| `file.open`                   | Open project                                  |
| `file.newProject`             | **Create new project**                        |
| `file.newFromTemplate`        | Create project from template                  |
| `file.newCompFromSelection`   | Create comp from selection                    |
| `file.interpretProxy`         | Interpret proxy footage                       |
| `file.interpretFootage`       | Interpret footage                             |
| `file.installScriptUIPanel`   | Install script UI panel                       |
| `file.installScript`          | Install script                                |
| `file.incrementAndSave`       | Increment and save version                    |
| `file.importVanishingPoint`   | Import Vanishing Point                        |
| `file.importTimeline`         | Import timeline (Premiere Pro)                |
| `file.importSolid`            | Import solid                                  |
| `file.importRecent`           | Import recent file                            |
| `file.importProject`          | Import project                                |
| `file.importPlaceholder`      | Import placeholder                            |
| `file.importMultiple`         | Import multiple files                         |
| `file.importLottie`           | Import Lottie animation                       |
| `file.importAep`              | Import AEP project                            |
| `file.import`                 | **Import files (Cmd+I)** — key for PSD import |
| `file.findMissing`            | Find missing footage                          |
| `file.exportTimeline`         | Export timeline                               |
| `file.exportLottie`           | Export Lottie                                 |
| `file.exportAep`              | Export to AEP                                 |
| `file.executeFile`            | Execute external file                         |
| `file.cycleBitDepth`          | Cycle project bit depth                       |
| `file.createProxy`            | Create proxy for footage                      |
| `file.consolidateFootage`     | Consolidate footage files                     |
| `file.collectFiles`           | Collect project files                         |
| `file.closeProject`           | Close project                                 |
| `file.close`                  | Close current item                            |
| `file.clearRecentFootage`     | Clear recent footage list                     |
| `file.clearRecent`            | Clear recent files                            |
| `file.checkOutput`            | Check output settings                         |
| `file.autoSave`               | Toggle auto-save                              |
| `file.applyInterpretation`    | Apply footage interpretation                  |


---

## Composition Management (`comp.*`) — 33 commands


| Command                        | Description                         |
| ------------------------------ | ----------------------------------- |
| `comp.workAreaToSelection`     | Set work area to selection          |
| `comp.workArea`                | Manage work area                    |
| `comp.vr.setView`              | Set VR view                         |
| `comp.vr.extractCubemap`       | Extract VR cubemap                  |
| `comp.vr.environments`         | List VR environments                |
| `comp.vr.createEnvironment`    | Create VR environment               |
| `comp.trimToWorkArea`          | Trim comp to work area              |
| `comp.settings`                | Composition settings (Cmd+K)        |
| `comp.setSwitch`               | Set comp switch                     |
| `comp.setPosterTime`           | Set poster time                     |
| `comp.scale`                   | Scale composition                   |
| `comp.savePreset`              | Save comp preset                    |
| `comp.saveFrameAsPsd`          | Save frame as PSD                   |
| `comp.saveFrameAsExr`          | Save frame as EXR                   |
| `comp.saveFrameAs`             | Save frame as image                 |
| `comp.revealInProject`         | Reveal comp in project panel        |
| `comp.responsiveTime`          | Responsive time settings            |
| `comp.renderer`                | Set renderer (classic3D/advanced3D) |
| `comp.presets`                 | List comp presets                   |
| `comp.openInEssentialGraphics` | Open in Essential Graphics          |
| `comp.open`                    | Open composition                    |
| `comp.new`                     | **New Composition (Cmd+N)**         |
| `comp.miniFlowchart`           | Show mini flowchart                 |
| `comp.info`                    | Show comp info                      |
| `comp.flowchart`               | Show flowchart                      |
| `comp.deletePreset`            | Delete comp preset                  |
| `comp.deleteAllMarkers`        | Delete all markers                  |
| `comp.cropToRegionOfInterest`  | Crop to region of interest          |
| `comp.cropToLayerBounds`       | Crop to layer bounds                |
| `comp.copyFrame`               | Copy frame                          |
| `comp.close`                   | Close composition                   |
| `comp.addMarker`               | Add marker to comp                  |
| `comp.activateRecent`          | Activate recent comp                |


---

## Layer Operations (`layer.*`) — 124 commands


| Command                         | Description                |
| ------------------------------- | -------------------------- |
| `layer.updateMarkersFromSource` | Update markers from source |
| `layer.unprecompose`            | Un-precompose layer        |
| `layer.unlockAll`               | Unlock all properties      |
| `layer.tree`                    | Show layer tree            |
| `layer.transform`               | Transform layer            |
| `layer.trackMatte`              | Set track matte            |
| `layer.timing`                  | Layer timing               |
| `layer.timeStretch`             | Time stretch               |
| `layer.timeReverse`             | Time reverse               |
| `layer.style.toggle`            | Toggle layer style         |
| `layer.style.stroke`            | Stroke style               |
| `layer.style.showAll`           | Show all styles            |
| `layer.style.satin`             | Satin style                |
| `layer.style.removeAll`         | Remove all styles          |
| `layer.style.remove`            | Remove style               |
| `layer.style.outerGlow`         | Outer Glow                 |
| `layer.style.options`           | Style options              |
| `layer.style.list`              | List styles                |
| `layer.style.innerShadow`       | Inner Shadow               |
| `layer.style.innerGlow`         | Inner Glow                 |
| `layer.style.gradientOverlay`   | Gradient Overlay           |
| `layer.style.globalLight`       | Global Light               |
| `layer.style.dropShadow`        | Drop Shadow                |
| `layer.style.convertToEditable` | Convert to editable styles |
| `layer.style.colorOverlay`      | Color Overlay              |
| `layer.style.bevelEmboss`       | Bevel and Emboss           |
| `layer.style.add`               | Add layer style            |
| `layer.stretchOutToTime`        | Stretch out to time        |
| `layer.stretchInToTime`         | Stretch in to time         |
| `layer.slipForward`             | Slip edit 1 frame later    |
| `layer.slipBack`                | Slip edit 1 frame earlier  |
| `layer.slip`                    | Slip edit                  |
| `layer.showAllVideo`            | Show all video layers      |
| `layer.setTransform`            | Set transform              |
| `layer.setTrackMatte`           | Set track matte            |
| `layer.settings`                | Layer settings             |
| `layer.setText`                 | Edit text content          |
| `layer.setSwitch`               | Set layer switch           |
| `layer.setParent`               | Set parent layer           |
| `layer.setMask`                 | Set mask                   |
| `layer.setComment`              | Set layer comment          |
| `layer.setBlendMode`            | Set blending mode          |
| `layer.sequence`                | Sequence layers            |
| `layer.selectPrevious`          | Select previous layer      |
| `layer.selectNext`              | Select next layer          |
| `layer.select`                  | Select layers              |
| `layer.sceneEditDetection`      | Scene edit detection       |
| `layer.sampling`                | Layer sampling             |
| `layer.revealSource`            | Reveal source              |
| `layer.revealInFinder`          | Reveal in Finder           |
| `layer.revealExpressionErrors`  | Reveal expression errors   |
| `layer.replaceSource`           | Replace layer source       |
| `layer.rename`                  | Rename layer               |
| `layer.quickSetAnchor`          | Quick set anchor           |
| `layer.quickOffset`             | Quick offset               |
| `layer.quality`                 | Layer quality              |
| `layer.precompose`              | Pre-compose layer          |
| `layer.openSource`              | Open source                |
| `layer.openLayer`               | Open layer                 |
| `layer.nudge`                   | Nudge layer                |
| `layer.newText`                 | New text layer             |
| `layer.newSolid`                | New solid layer            |
| `layer.newShape`                | New shape layer            |
| `layer.newPrimitive`            | New primitive layer        |
| `layer.newNull`                 | New null layer             |
| `layer.newModel`                | New model layer            |
| `layer.newLight`                | New light layer            |
| `layer.newContentAwareFill`     | New content-aware fill     |
| `layer.newCamera`               | New camera layer           |
| `layer.newAdjustment`           | New adjustment layer       |
| `layer.new3dPrimitive`          | New 3D primitive           |
| `layer.moveOutToEnd`            | Move to end of comp        |
| `layer.moveLater10`             | Move 10 frames later       |
| `layer.moveLater`               | Move later                 |
| `layer.moveInToStart`           | Move to start of comp      |
| `layer.moveEarlier10`           | Move 10 frames earlier     |
| `layer.moveEarlier`             | Move earlier               |
| `layer.mask.unlockAll`          | Unlock all masks           |
| `layer.mask.shape`              | Mask shape                 |
| `layer.mask.set`                | Set mask                   |
| `layer.mask.selectPrevious`     | Select previous mask       |
| `layer.mask.selectNext`         | Select next mask           |
| `layer.mask.reset`              | Reset mask                 |
| `layer.mask.removeAll`          | Remove all masks           |
| `layer.mask.remove`             | Remove mask                |
| `layer.mask.motionBlur`         | Mask motion blur           |
| `layer.mask.mode`               | Mask mode                  |
| `layer.mask.lockOthers`         | Lock other masks           |
| `layer.mask.lock`               | Lock mask                  |
| `layer.mask.invert`             | Invert mask                |
| `layer.mask.hideLocked`         | Hide locked masks          |
| `layer.mask.featherFalloff`     | Mask feather falloff       |
| `layer.markersLock`             | Lock markers               |
| `layer.lightSettings`           | Light settings             |
| `layer.hideOtherVideo`          | Hide other video           |
| `layer.freezeOnLastFrame`       | Freeze on last frame       |
| `layer.freezeFrame`             | Freeze frame               |
| `layer.frameBlending`           | Frame blending             |
| `layer.extendSelectionPrevious` | Extend selection previous  |
| `layer.extendSelectionNext`     | Extend selection next      |
| `layer.expressions`             | Layer expressions          |
| `layer.environment`             | Layer environment          |
| `layer.enableTimeRemap`         | Enable time remap          |
| `layer.enablePerChar3D`         | Enable per-character 3D    |
| `layer.distribute`              | Distribute layers          |
| `layer.deleteAllMarkers`        | Delete all markers         |
| `layer.create`                  | Create layer               |
| `layer.channels`                | Layer channels             |
| `layer.centerAnchor`            | Center anchor              |
| `layer.castsShadows`            | Casts shadows              |
| `layer.cameraSettings`          | Camera settings            |
| `layer.autoTrace`               | Auto trace                 |
| `layer.autoOrient`              | Auto-orient                |
| `layer.arrange`                 | Arrange layers             |
| `layer.applyTextPreset`         | Apply text preset          |
| `layer.alignVideoToData`        | Align video to data        |
| `layer.align`                   | Align layers               |
| `layer.addTextSelector`         | Add text selector          |
| `layer.addTextAnimatorProperty` | Add text animator property |
| `layer.addTextAnimator`         | Add text animator          |
| `layer.addShapeItem`            | Add shape item             |
| `layer.addMask`                 | Add mask                   |
| `layer.addMarker`               | Add marker                 |
| `layer.addItem`                 | Add item                   |


---

## Property Operations (`prop.*`) — 18 commands


| Command                             | Description                     |
| ----------------------------------- | ------------------------------- |
| `prop.toggleKey`                    | Toggle key                      |
| `prop.toggleAnimation`              | **Toggle animation (keyframe)** |
| `prop.setGroupEnabled`              | Set group enabled               |
| `prop.setExpression`                | Set expression                  |
| `prop.set`                          | **Set property value**          |
| `prop.separateDimensions`           | Separate dimensions             |
| `prop.select`                       | Select property                 |
| `prop.reset`                        | Reset property                  |
| `prop.renameGroup`                  | Rename group                    |
| `prop.removeGroup`                  | Remove group                    |
| `prop.pickWhip`                     | Pick whip                       |
| `prop.get`                          | Get property value              |
| `prop.editGradient`                 | Edit gradient                   |
| `prop.duplicateGroup`               | Duplicate group                 |
| `prop.deselect`                     | Deselect                        |
| `prop.convertExpressionToKeyframes` | Convert expression to keyframes |
| `prop.addKey`                       | **Add keyframe**                |


---

## Keyframe Operations (`keys.*`) — 37 commands


| Command                   | Description              |
| ------------------------- | ------------------------ |
| `keys.wiggle`             | Wiggle keyframes         |
| `keys.velocity`           | Set velocity             |
| `keys.transform`          | Transform keyframes      |
| `keys.toggleTransform`    | Toggle transform         |
| `keys.toggleHold`         | Toggle hold keyframe     |
| `keys.timeReverse`        | Time reverse keyframes   |
| `keys.smooth`             | Smooth keyframes         |
| `keys.setSpatialTangents` | Set spatial tangents     |
| `keys.setMuted`           | Mute keyframes           |
| `keys.setLabel`           | Set keyframe label       |
| `keys.setEase`            | Set ease                 |
| `keys.set`                | Set keyframe             |
| `keys.selectPrevious`     | Select previous keyframe |
| `keys.selectLabelGroup`   | Select label group       |
| `keys.selectFollowing`    | Select following         |
| `keys.selectEqual`        | Select equal             |
| `keys.selectAll`          | Select all keyframes     |
| `keys.select`             | Select keyframes         |
| `keys.rpfCameraImport`    | RPF camera import        |
| `keys.quickOffset`        | Quick offset             |
| `keys.paste`              | Paste keyframes          |
| `keys.nudgeForward10`     | Nudge forward 10         |
| `keys.nudgeForward`       | Nudge forward            |
| `keys.nudgeBackward10`    | Nudge backward 10        |
| `keys.nudgeBackward`      | Nudge backward           |
| `keys.nudge`              | Nudge keyframes          |
| `keys.move`               | Move keyframes           |
| `keys.interpolation`      | Set interpolation        |
| `keys.info`               | Keyframe info            |
| `keys.exponentialScale`   | Exponential scale        |
| `keys.easyEaseOut`        | Easy ease out            |
| `keys.easyEaseIn`         | Easy ease in             |
| `keys.easyEase`           | Easy ease                |
| `keys.deselectAll`        | Deselect all             |
| `keys.delete`             | Delete keyframes         |
| `keys.copy`               | Copy keyframes           |
| `keys.audioToKeyframes`   | Audio to keyframes       |


---

## Render Queue (`renderQueue.*`) — 20 commands


| Command                          | Description            |
| -------------------------------- | ---------------------- |
| `renderQueue.templates`          | Render queue templates |
| `renderQueue.stop`               | Stop render            |
| `renderQueue.setTemplateDefault` | Set default template   |
| `renderQueue.setRenderSettings`  | Set render settings    |
| `renderQueue.setRender`          | Set render flag        |
| `renderQueue.setOverflowFolders` | Set overflow folders   |
| `renderQueue.setOutputModule`    | Set output module      |
| `renderQueue.setOutput`          | Set output path        |
| `renderQueue.setNotify`          | Set notification       |
| `renderQueue.setLog`             | Set log                |
| `renderQueue.saveTemplate`       | Save template          |
| `renderQueue.render`             | **Render queue**       |
| `renderQueue.remove`             | Remove queue item      |
| `renderQueue.move`               | Move queue item        |
| `renderQueue.list`               | List queue items       |
| `renderQueue.formats`            | List output formats    |
| `renderQueue.duplicate`          | Duplicate queue item   |
| `renderQueue.deleteTemplate`     | Delete template        |
| `renderQueue.applyTemplate`      | Apply template         |
| `renderQueue.add`                | Add to render queue    |


---

## Render Operations (`render.*`) — 4 commands


| Command                     | Description             |
| --------------------------- | ----------------------- |
| `render.saveCurrentPreview` | Save current preview    |
| `render.preRender`          | Pre-render              |
| `render.backend`            | Set render backend (gpu |
| `render.addOutputModule`    | Add output module       |


---

## Effect Operations (`effect.*`) — 25 commands


| Command                  | Description        |
| ------------------------ | ------------------ |
| `effect.warning`         | Effect warning     |
| `effect.toggle`          | Toggle effect      |
| `effect.swapTintColors`  | Swap tint colors   |
| `effect.setLabel`        | Set effect label   |
| `effect.reset`           | Reset effect       |
| `effect.reorder`         | Reorder effects    |
| `effect.removeAll`       | Remove all effects |
| `effect.remove`          | Remove effect      |
| `effect.plugins.load`    | Load plugin        |
| `effect.plugins.list`    | List plugins       |
| `effect.plugins.install` | Install plugin     |
| `effect.pickCryptomatte` | Pick cryptomatte   |
| `effect.pickColor`       | Pick color         |
| `effect.paste`           | Paste effect       |
| `effect.manage`          | Manage effect      |
| `effect.list`            | List effects       |
| `effect.helpers.scan`    | Scan helpers       |
| `effect.helpers.load`    | Load helpers       |
| `effect.helpers.list`    | List helpers       |
| `effect.editDropdown`    | Edit dropdown      |
| `effect.duplicate`       | Duplicate effect   |
| `effect.cryptomatteAt`   | Cryptomatte at     |
| `effect.copy`            | Copy effect        |
| `effect.applyLast`       | Apply last effect  |
| `effect.apply`           | Apply effect       |


---

## Camera Operations (`camera.*`) — 20 commands


| Command                   | Description         |
| ------------------------- | ------------------- |
| `camera.stereoRig`        | Stereo rig          |
| `camera.solveStatus`      | Solve status        |
| `camera.setGroundPlane`   | Set ground plane    |
| `camera.setFocusToLayer`  | Focus to layer      |
| `camera.selectPoints`     | Select points       |
| `camera.points`           | Camera points       |
| `camera.pan`              | Pan camera          |
| `camera.orbitNull`        | Orbit null          |
| `camera.orbit`            | Orbit camera        |
| `camera.linkFocusToPoi`   | Link focus to POI   |
| `camera.linkFocusToLayer` | Link focus to layer |
| `camera.fromView`         | From view           |
| `camera.fromModel`        | From model          |
| `camera.exportBlender`    | Export Blender      |
| `camera.dolly`            | Dolly camera        |
| `camera.deletePoints`     | Delete points       |
| `camera.createFromSolve`  | Create from solve   |
| `camera.create`           | **Create camera**   |
| `camera.cancel`           | Cancel camera       |
| `camera.analyze`          | Analyze camera      |


---

## Mask Operations (`mask.*`) — 18 commands


| Command                     | Description           |
| --------------------------- | --------------------- |
| `mask.setVertex`            | Set mask vertex       |
| `mask.setRoundness`         | Set mask roundness    |
| `mask.setClosed`            | Set mask closed       |
| `mask.selectVertices`       | Select vertices       |
| `mask.removeAll`            | Remove all masks      |
| `mask.remove`               | Remove mask           |
| `mask.new`                  | New mask              |
| `mask.moveVertices`         | Move vertices         |
| `mask.interpolationOptions` | Interpolation options |
| `mask.interpolate`          | Interpolate           |
| `mask.insertVertex`         | Insert vertex         |
| `mask.featherPoint.set`     | Set feather point     |
| `mask.featherPoint.remove`  | Remove feather point  |
| `mask.featherPoint.list`    | List feather points   |
| `mask.featherPoint.add`     | Add feather point     |
| `mask.deleteVertices`       | Delete vertices       |
| `mask.convertVertex`        | Convert vertex        |
| `mask.addVertex`            | Add vertex            |


---

## Track Operations (`track.*`) — 22 commands


| Command                         | Description               |
| ------------------------------- | ------------------------- |
| `track.warpStabilizer`          | Warp stabilizer           |
| `track.stop`                    | Stop tracking             |
| `track.status`                  | Tracking status           |
| `track.stabilize`               | Stabilize                 |
| `track.setType`                 | Set track type            |
| `track.setTarget`               | Set target                |
| `track.setPoint`                | Set point                 |
| `track.select`                  | Select track              |
| `track.reset`                   | Reset track               |
| `track.property`                | Track property            |
| `track.optionsDialog`           | Options dialog            |
| `track.options`                 | Track options             |
| `track.new`                     | New track                 |
| `track.motion`                  | Motion tracking           |
| `track.maskMethod`              | Mask method               |
| `track.mask`                    | Mask tracking             |
| `track.extractFaceMeasurements` | Extract face measurements |
| `track.editTargetDialog`        | Edit target dialog        |
| `track.delete`                  | Delete track              |
| `track.camera`                  | Camera tracking           |
| `track.apply`                   | Apply track               |
| `track.analyze`                 | Analyze track             |


---

## Text Operations (`text.*`) — 14 commands


| Command                   | Description          |
| ------------------------- | -------------------- |
| `text.setSelection`       | Set text selection   |
| `text.removeAllAnimators` | Remove all animators |
| `text.presets`            | Text presets         |
| `text.moveCaret`          | Move caret           |
| `text.insert`             | Insert text          |
| `text.fonts`              | List fonts           |
| `text.fontFeatures`       | Font features        |
| `text.endEdit`            | End text edit        |
| `text.edit`               | Edit text            |
| `text.deleteSurrounding`  | Delete surrounding   |
| `text.delete`             | Delete text          |
| `text.animatorProperties` | Animator properties  |
| `text.animatorFontAxes`   | Animator font axes   |
| `text.addSelector`        | Add selector         |


---

## Edit Operations (`edit.*`) — 27 commands


| Command                              | Description              |
| ------------------------------------ | ------------------------ |
| `edit.undo`                          | Undo                     |
| `edit.splitLayer`                    | Split layer              |
| `edit.selectLabelGroup`              | Select label group       |
| `edit.selectAll`                     | Select all               |
| `edit.redo`                          | Redo                     |
| `edit.purgeUndo`                     | Purge undo               |
| `edit.purge`                         | Purge                    |
| `edit.pasteTextMatchFormatting`      | Paste with formatting    |
| `edit.pasteTextFormattingOnly`       | Paste text only          |
| `edit.pasteSvg`                      | Paste SVG                |
| `edit.pasteReversedKeyframes`        | Paste reversed keyframes |
| `edit.paste`                         | Paste                    |
| `edit.liftWorkArea`                  | Lift work area           |
| `edit.label`                         | Label                    |
| `edit.history.list`                  | History list             |
| `edit.history.goto`                  | Go to history state      |
| `edit.history`                       | History                  |
| `edit.extractWorkArea`               | Extract work area        |
| `edit.editOriginal`                  | Edit original            |
| `edit.duplicate`                     | Duplicate                |
| `edit.deselectAll`                   | Deselect all             |
| `edit.cut`                           | Cut                      |
| `edit.copyWithRelativePropertyLinks` | Copy relative links      |
| `edit.copyWithPropertyLinks`         | Copy property links      |
| `edit.copyExpressionOnly`            | Copy expression only     |
| `edit.copy`                          | Copy                     |
| `edit.clear`                         | Clear                    |


---

## View Operations (`view.*`) — 78 commands


| Command                       | Description              |
| ----------------------------- | ------------------------ |
| `view.zoomOut`                | Zoom out                 |
| `view.zoomIn`                 | Zoom in                  |
| `view.takeSnapshot`           | Take snapshot            |
| `view.splitLockedViewer`      | Split locked viewer      |
| `view.snapToGuides`           | Snap to guides           |
| `view.snapToGrid`             | Snap to grid             |
| `view.snappingOptions`        | Snapping options         |
| `view.snapping`               | Snapping                 |
| `view.simulateOutput`         | Simulate output          |
| `view.showSnapshot`           | Show snapshot            |
| `view.shareViewOptions`       | Share view options       |
| `view.setRegionOfInterest`    | Set region of interest   |
| `view.setPaneView`            | Set pane view            |
| `view.set3DViewCamera`        | Set 3D view camera       |
| `view.set3DView`              | Set 3D view              |
| `view.rulers`                 | Rulers                   |
| `view.res.third`              | Resolution third         |
| `view.res.quarter`            | Resolution quarter       |
| `view.res.half`               | Resolution half          |
| `view.res.full`               | Resolution full          |
| `view.resetExposure`          | Reset exposure           |
| `view.reset3DView`            | Reset 3D view            |
| `view.res.custom`             | Resolution custom        |
| `view.res.auto`               | Resolution auto          |
| `view.removeGuide`            | Remove guide             |
| `view.panelBackground`        | Panel background         |
| `view.options`                | View options             |
| `view.newViewer`              | New viewer               |
| `view.moveGuide`              | Move guide               |
| `view.lookAtSelected`         | Look at selected         |
| `view.lookAtAll`              | Look at all              |
| `view.lockGuides`             | Lock guides              |
| `view.layout`                 | Layout                   |
| `view.layerControls`          | Layer controls           |
| `view.importGuides`           | Import guides            |
| `view.guides`                 | Guides                   |
| `view.grid`                   | Grid                     |
| `view.get3D`                  | Get 3D                   |
| `view.fullScreen`             | Full screen              |
| `view.fastPreviews.wireframe` | Wireframe preview        |
| `view.fastPreviews.off`       | Preview off              |
| `view.fastPreviews.fastDraft` | Fast draft preview       |
| `view.fastPreviews.draft`     | Draft preview            |
| `view.fastPreviews.adaptive`  | Adaptive preview         |
| `view.fastPreviewMode`        | Fast preview mode        |
| `view.extendedViewer`         | Extended viewer          |
| `view.exposure`               | Exposure                 |
| `view.exportGuides`           | Export guides            |
| `view.displayColorManagement` | Display color management |
| `view.displayColor`           | Display color            |
| `view.customRgb`              | Custom RGB               |
| `view.convertGuides`          | Convert guides           |
| `view.closeLockedViewer`      | Close locked viewer      |
| `view.clearGuides`            | Clear guides             |
| `view.channel.rgbStraight`    | RGB straight channel     |
| `view.channel.redColorized`   | Red colorized channel    |
| `view.channel.red`            | Red channel              |
| `view.channel.greenColorized` | Green colorized channel  |
| `view.channel.green`          | Green channel            |
| `view.channel.blueColorized`  | Blue colorized channel   |
| `view.channel.blue`           | Blue channel             |
| `view.channel.alpha`          | Alpha channel            |
| `view.channel`                | Channel                  |
| `view.assign3dShortcut`       | Assign 3D shortcut       |
| `view.addPercentGuide`        | Add percent guide        |
| `view.addGuide`               | Add guide                |
| `view.3d.top`                 | 3D top view              |
| `view.3d.right`               | 3D right view            |
| `view.3d.left`                | 3D left view             |
| `view.3d.last`                | 3D last view             |
| `view.3d.front`               | 3D front view            |
| `view.3d.default`             | 3D default view          |
| `view.3d.custom3`             | 3D custom 3              |
| `view.3d.custom2`             | 3D custom 2              |
| `view.3d.custom1`             | 3D custom 1              |
| `view.3d.bottom`              | 3D bottom view           |
| `view.3d.back`                | 3D back view             |
| `view.3d.activeCamera`        | 3D active camera         |


---

## Paint Operations (`paint.*`) — 6 commands


| Command                | Description      |
| ---------------------- | ---------------- |
| `paint.stroke`         | Paint stroke     |
| `paint.setCloneSource` | Set clone source |
| `paint.removeStroke`   | Remove stroke    |
| `paint.presets`        | Paint presets    |
| `paint.options`        | Paint options    |
| `paint.brushPreset`    | Brush preset     |


---

## Roto Brush (`roto.*`) — 14 commands


| Command               | Description         |
| --------------------- | ------------------- |
| `roto.unfreeze`       | Unfreeze roto       |
| `roto.stroke`         | Roto stroke         |
| `roto.status`         | Roto status         |
| `roto.span`           | Roto span           |
| `roto.propagate`      | Propagate roto      |
| `roto.options`        | Roto options        |
| `roto.model.select`   | Select roto model   |
| `roto.models`         | List roto models    |
| `roto.model.remove`   | Remove roto model   |
| `roto.model.install`  | Install roto model  |
| `roto.model.download` | Download roto model |
| `roto.freeze`         | Freeze roto         |
| `roto.clearStrokes`   | Clear roto strokes  |
| `roto.cancel`         | Cancel roto         |


---

## Library (`library.*`) — 8 commands


| Command                 | Description            |
| ----------------------- | ---------------------- |
| `library.update`        | Update plugins         |
| `library.uninstall`     | Uninstall plugin       |
| `library.refresh`       | Refresh catalog        |
| `library.preview`       | Preview plugin         |
| `library.missing`       | Missing effects        |
| `library.loadInstalled` | Load installed plugins |
| `library.list`          | List plugins           |
| `library.install`       | Install plugin         |


---

## Essential Graphics (`essential.*`) — 22 commands


| Command                    | Description                             |
| -------------------------- | --------------------------------------- |
| `essential.addComment`     | Add comment to Essential Graphics layer |
| `essential.addGroup`       | Add group to Essential Graphics         |
| `essential.addMedia`       | Add media to Essential Graphics         |
| `essential.addMirror`      | Add mirror to Essential Graphics        |
| `essential.addProperty`    | Add property to Essential Graphics      |
| `essential.canAdd`         | Check if item can be added              |
| `essential.exportTemplate` | Export Essential Graphics template      |
| `essential.importTemplate` | Import Essential Graphics template      |
| `essential.instance`       | Create Essential Graphics instance      |
| `essential.linkProperty`   | Link property to source                 |
| `essential.list`           | List Essential Graphics items           |
| `essential.move`           | Move Essential Graphics item            |
| `essential.pushToComp`     | Push to composition                     |
| `essential.remove`         | Remove Essential Graphics item          |
| `essential.rename`         | Rename Essential Graphics item          |
| `essential.revert`         | Revert Essential Graphics               |
| `essential.set`            | Set Essential Graphics property         |
| `essential.setName`        | Set name                                |
| `essential.setPrimary`     | Set primary layer                       |
| `essential.soloSupported`  | Check solo support                      |
| `essential.templateInfo`   | Template info                           |
| `essential.unlinkProperty` | Unlink property                         |


---

## View Extensions (`view.*`) — 17 additional commands


| Command                 | Description          |
| ----------------------- | -------------------- |
| `view.3d.activeCamera`  | Set 3D active camera |
| `view.3d.back`          | 3D back view         |
| `view.3d.bottom`        | 3D bottom view       |
| `view.3d.custom1`       | 3D custom view 1     |
| `view.3d.custom2`       | 3D custom view 2     |
| `view.3d.custom3`       | 3D custom view 3     |
| `view.3d.default`       | 3D default view      |
| `view.3d.front`         | 3D front view        |
| `view.3d.last`          | 3D last view         |
| `view.3d.left`          | 3D left view         |
| `view.3d.right`         | 3D right view        |
| `view.3d.top`           | 3D top view          |
| `view.assign3dShortcut` | Assign 3D shortcut   |
| `view.get3D`            | Get 3D view state    |
| `view.reset3DView`      | Reset 3D view        |
| `view.set3DView`        | Set 3D view          |
| `view.set3DViewCamera`  | Set 3D view camera   |


---

## Time Operations (`time.*`) — 17 commands


| Command               | Description             |
| --------------------- | ----------------------- |
| `time.back10`         | Go back 10 frames       |
| `time.end`            | Go to end               |
| `time.forward10`      | Go forward 10 frames    |
| `time.go`             | Go to specific time     |
| `time.layerIn`        | Set layer in-point      |
| `time.layerOut`       | Set layer out-point     |
| `timeline.revealMask` | Reveal mask on timeline |
| `time.nextFrame`      | Next frame              |
| `time.nextInOut`      | Next in/out point       |
| `time.nextKey`        | Next keyframe           |
| `time.previousFrame`  | Previous frame          |
| `time.previousInOut`  | Previous in/out point   |
| `time.previousKey`    | Previous keyframe       |
| `time.set`            | Set current time        |
| `time.start`          | Go to start             |
| `time.step`           | Step by frame           |
| `time.workAreaEnd`    | Set work area end       |
| `time.workAreaStart`  | Set work area start     |


---

## Footage Management (`footage.*`) — 12 commands


| Command                    | Description            |
| -------------------------- | ---------------------- |
| `footage.check`            | Check footage status   |
| `footage.clearInOut`       | Clear in/out points    |
| `footage.info`             | Footage information    |
| `footage.missing`          | Find missing footage   |
| `footage.open`             | Open footage source    |
| `footage.overlayEdit`      | Overlay edit           |
| `footage.relink`           | Relink footage         |
| `footage.reloadChanged`    | Reload changed footage |
| `footage.rippleInsertEdit` | Ripple insert edit     |
| `footage.setIn`            | Set in-point           |
| `footage.setOut`           | Set out-point          |
| `footage.setTime`          | Set time               |


---

## Application (`app.*`) — 12 commands


| Command                 | Description             |
| ----------------------- | ----------------------- |
| `app.about`             | About dialog            |
| `app.capabilities`      | Show capabilities       |
| `app.commandPalette`    | Open command palette    |
| `app.find`              | Find                    |
| `app.gpuInfo`           | GPU information         |
| `app.hide`              | Hide application        |
| `app.hideOthers`        | Hide other applications |
| `app.keyboardShortcuts` | Keyboard shortcuts      |
| `app.quit`              | Quit application        |
| `app.settings`          | Application settings    |
| `app.showAll`           | Show all                |
| `app.templates`         | List templates          |


---

## Puppet (`puppet.*`) — 10 commands


| Command                | Description        |
| ---------------------- | ------------------ |
| `puppet.addPin`        | Add puppet pin     |
| `puppet.follow`        | Puppet follow mode |
| `puppet.info`          | Puppet information |
| `puppet.mesh`          | Puppet mesh        |
| `puppet.movePin`       | Move puppet pin    |
| `puppet.recordOptions` | Record options     |
| `puppet.recordPin`     | Record pin         |
| `puppet.removePin`     | Remove pin         |
| `puppet.selectPins`    | Select pins        |
| `puppet.setPin`        | Set pin position   |


---

## Window Management (`window.*`) — 10 commands


| Command                          | Description               |
| -------------------------------- | ------------------------- |
| `window.assignWorkspaceShortcut` | Assign workspace shortcut |
| `window.editWorkspaces`          | Edit workspaces           |
| `window.panel`                   | Toggle panel              |
| `window.resetWorkspace`          | Reset workspace           |
| `window.restoreScriptPanels`     | Restore script panels     |
| `window.saveWorkspace`           | Save workspace            |
| `window.saveWorkspaceAs`         | Save workspace as         |
| `window.scriptPanel`             | Script panel              |
| `window.workspace`               | Manage workspaces         |


---

## Animation (`anim.*`) — 9 commands


| Command                   | Description                     |
| ------------------------- | ------------------------------- |
| `anim.addKeyframe`        | Add keyframe                    |
| `anim.applyBuiltinPreset` | Apply built-in animation preset |
| `anim.applyPreset`        | Apply animation preset          |
| `anim.applyRecentPreset`  | Apply recent preset             |
| `anim.browsePresets`      | Browse animation presets        |
| `anim.builtinPresets`     | List built-in presets           |
| `anim.clearRecentPresets` | Clear recent presets            |
| `anim.reveal`             | Reveal animation                |
| `anim.savePreset`         | Save animation preset           |


---

## Shape (`shape.*`) — 8 commands


| Command               | Description         |
| --------------------- | ------------------- |
| `shape.dashes.add`    | Add dash            |
| `shape.dashes.remove` | Remove dash         |
| `shape.fillStroke`    | Set fill and stroke |
| `shape.newPath`       | New shape path      |
| `shape.newShape`      | New shape           |
| `shape.stroke.taper`  | Stroke taper        |
| `shape.stroke.wave`   | Stroke wave         |
| `shape.toolOptions`   | Shape tool options  |


---

## Shortcuts (`shortcuts.*`) — 7 commands


| Command               | Description         |
| --------------------- | ------------------- |
| `shortcuts.conflicts` | Check for conflicts |
| `shortcuts.export`    | Export shortcuts    |
| `shortcuts.import`    | Import shortcuts    |
| `shortcuts.list`      | List shortcuts      |
| `shortcuts.preset`    | Shortcut preset     |
| `shortcuts.reset`     | Reset shortcuts     |
| `shortcuts.set`       | Set shortcut        |


---

## Path / Paths (`path.*`, `paths.*`) — 10 commands


| Command                   | Description         |
| ------------------------- | ------------------- |
| `path.convertToBezier`    | Convert to Bézier   |
| `path.freeTransform`      | Free transform path |
| `path.groupShapes`        | Group shapes        |
| `path.rotoBezier`         | Root Bézier         |
| `path.setFirstVertex`     | Set first vertex    |
| `path.toggleClosed`       | Toggle closed path  |
| `path.ungroupShapes`      | Ungroup shapes      |
| `paths.nullsFollowPoints` | Nulls follow points |
| `paths.pointsFollowNulls` | Points follow nulls |
| `paths.tracePath`         | Trace path          |


---

## Media Browser (`mediaBrowser.*`) — 7 commands


| Command                       | Description          |
| ----------------------------- | -------------------- |
| `mediaBrowser.action`         | Media browser action |
| `mediaBrowser.addFavorite`    | Add to favorites     |
| `mediaBrowser.fileInfo`       | File info            |
| `mediaBrowser.go`             | Navigate to          |
| `mediaBrowser.import`         | Import media         |
| `mediaBrowser.list`           | List media           |
| `mediaBrowser.removeFavorite` | Remove favorite      |


---

## Playback (`playback.*`) — 6 commands


| Command                  | Description           |
| ------------------------ | --------------------- |
| `playback.audio`         | Toggle audio          |
| `playback.cacheWhenIdle` | Cache when idle       |
| `playback.scrubAudio`    | Scrub audio           |
| `playback.settings.get`  | Get playback settings |
| `playback.settings.set`  | Set playback settings |
| `playback.toggle`        | Toggle play/pause     |


---

## Templates (`templates.*`) — 5 commands


| Command               | Description      |
| --------------------- | ---------------- |
| `templates.create`    | Create template  |
| `templates.delete`    | Delete template  |
| `templates.list`      | List templates   |
| `templates.saveAs`    | Save template as |
| `templates.thumbnail` | Get thumbnail    |


---

## Preferences (`prefs.*`) — 5 commands


| Command       | Description       |
| ------------- | ----------------- |
| `prefs.get`   | Get preference    |
| `prefs.open`  | Open preferences  |
| `prefs.pages` | Preference pages  |
| `prefs.reset` | Reset preferences |
| `prefs.set`   | Set preference    |


---

## Object Matte (`objectMatte.*`) — 5 commands


| Command                 | Description            |
| ----------------------- | ---------------------- |
| `objectMatte.apply`     | Apply object matte     |
| `objectMatte.freeze`    | Freeze object matte    |
| `objectMatte.propagate` | Propagate object matte |
| `objectMatte.status`    | Object matte status    |
| `objectMatte.unfreeze`  | Unfreeze object matte  |


---

## Markers (`markers.*`) — 5 commands


| Command           | Description     |
| ----------------- | --------------- |
| `markers.convert` | Convert markers |
| `markers.delete`  | Delete markers  |
| `markers.list`    | List markers    |
| `markers.nested`  | Nested markers  |
| `markers.set`     | Set marker      |


---

## Learn (`learn.*`) — 5 commands


| Command       | Description         |
| ------------- | ------------------- |
| `learn.list`  | List learn sessions |
| `learn.start` | Start learn         |
| `learn.state` | Learn state         |
| `learn.step`  | Step learn          |
| `learn.stop`  | Stop learn          |


---

## Face (`face.*`) — 5 commands


| Command               | Description         |
| --------------------- | ------------------- |
| `face.model.download` | Download face model |
| `face.model.install`  | Install face model  |
| `face.model.remove`   | Remove face model   |
| `face.models`         | List face models    |
| `face.model.select`   | Select face model   |


---

## Script (`script.*`) — 4 commands


| Command                | Description          |
| ---------------------- | -------------------- |
| `script.run`           | Run script           |
| `script.runTasks`      | Run script tasks     |
| `script.settings.get`  | Get script settings  |
| `script.settings.save` | Save script settings |


---

## Script UI (`scriptui.*`) — 8 commands


| Command                | Description           |
| ---------------------- | --------------------- |
| `scriptui.click`       | Script UI click       |
| `scriptui.close`       | Close script UI       |
| `scriptui.fileDialog`  | File dialog           |
| `scriptui.fileDialogs` | Multiple file dialogs |
| `scriptui.get`         | Get script UI state   |
| `scriptui.list`        | List script UI items  |
| `scriptui.mouse`       | Mouse interaction     |
| `scriptui.resize`      | Resize                |
| `scriptui.set`         | Set script UI         |


---

## Material (`material.*`) — 4 commands


| Command                    | Description                   |
| -------------------------- | ----------------------------- |
| `material.duplicateAssign` | Duplicate and assign material |
| `material.reset`           | Reset material                |
| `material.revealSource`    | Reveal material source        |
| `material.set`             | Set material                  |


---

## Warp (`warp.*`) — 3 commands


| Command        | Description  |
| -------------- | ------------ |
| `warp.analyze` | Analyze warp |
| `warp.cancel`  | Cancel warp  |
| `warp.status`  | Warp status  |


---

## Storage (`storage.*`) — 3 commands


| Command           | Description        |
| ----------------- | ------------------ |
| `storage.clear`   | Clear storage      |
| `storage.info`    | Storage info       |
| `storage.persist` | Persist to storage |


---

## Light (`light.*`) — 3 commands


| Command                       | Description            |
| ----------------------------- | ---------------------- |
| `light.controlWithCamera`     | Control with camera    |
| `light.environmentBackground` | Environment background |
| `light.fromModel`             | Light from model       |


---

## Jobs (`jobs.*`) — 3 commands


| Command       | Description           |
| ------------- | --------------------- |
| `jobs.cancel` | Cancel background job |
| `jobs.list`   | List background jobs  |
| `jobs.wait`   | Wait for job          |


---

## Liquify (`liquify.*`) — 2 commands


| Command          | Description    |
| ---------------- | -------------- |
| `liquify.clear`  | Clear liquify  |
| `liquify.stroke` | Liquify stroke |


---

## Keys (`keys.*`) — 2 additional commands


| Command                | Description                        |
| ---------------------- | ---------------------------------- |
| `keys.nudgeBackward10` | Nudge keyframes backward 10 frames |
| `keys.nudgeForward10`  | Nudge keyframes forward 10 frames  |


---

## Expression (`expr.*`) — 2 commands


| Command             | Description              |
| ------------------- | ------------------------ |
| `expr.errors`       | Expression errors        |
| `expr.languageMenu` | Expression language menu |


---

## Content Fill (`contentFill.*`) — 2 commands


| Command                | Description           |
| ---------------------- | --------------------- |
| `contentFill.generate` | Generate content fill |
| `contentFill.set`      | Set content fill      |


---

## Command / Engine (`command.*`, `engine.*`) — 3 commands


| Command            | Description                 |
| ------------------ | --------------------------- |
| `command.describe` | Describe a command          |
| `command.list`     | List all commands           |
| `engine.batch`     | Execute a batch of commands |


---

## Editor (`editor.*`) — 1 command


| Command        | Description  |
| -------------- | ------------ |
| `editor.state` | Editor state |


---

## Effects (`effects.*`) — 1 command


| Command                         | Description                      |
| ------------------------------- | -------------------------------- |
| `effects.copyPresetsFolderPath` | Copy effects presets folder path |


---

## Item (`item.*`) — 1 command


| Command         | Description   |
| --------------- | ------------- |
| `item.metadata` | Item metadata |


---

## Journal (`journal.*`) — 1 command


| Command          | Description    |
| ---------------- | -------------- |
| `journal.export` | Export journal |


---

## Motion (`motion.*`) — 1 command


| Command         | Description   |
| --------------- | ------------- |
| `motion.sketch` | Motion sketch |


---

## Scopes (`scopes.*`) — 1 command


| Command          | Description    |
| ---------------- | -------------- |
| `scopes.analyze` | Analyze scopes |


---

## Project (`project.*`) — 13 commands


| Command                             | Description                 |
| ----------------------------------- | --------------------------- |
| `project.delete`                    | Delete project item         |
| `project.deleteWithoutConfirmation` | Delete without confirmation |
| `project.duplicate`                 | Duplicate project item      |
| `project.move`                      | Move project item           |
| `project.newFolder`                 | New project folder          |
| `project.rename`                    | Rename project item         |
| `project.select`                    | Select project item         |
| `project.setComment`                | Set project comment         |
| `project.setLabel`                  | Set project label           |
| `project.setProjectComment`         | Set project-wide comment    |
| `project.summary`                   | Project summary             |
| `project.usage`                     | Project usage               |
| `project.usedIn`                    | Show used in                |


---

## Help (`help.*`) — 14 commands


| Command                | Description         |
| ---------------------- | ------------------- |
| `help.appPage`         | Open app page       |
| `help.discord`         | Open Discord        |
| `help.docs`            | Open documentation  |
| `help.enableLogging`   | Enable logging      |
| `help.exportRepro`     | Export reproduction |
| `help.github`          | Open GitHub         |
| `help.inAppTutorials`  | In-app tutorials    |
| `help.onlineTutorials` | Online tutorials    |
| `help.reportIssue`     | Report issue        |
| `help.revealLogFile`   | Reveal log file     |
| `help.sibling`         | Sibling project     |
| `help.systemInfo`      | System info         |
| `help.systemReport`    | System report       |
| `help.website`         | Open website        |


---

## Key Parameters (CLI-level)


| Flag                          | Description                                       |
| ----------------------------- | ------------------------------------------------- |
| `--project <file.ecproj>`     | Target project file                               |
| `--empty`                     | Start empty (no persistence across separate runs) |
| `--demo`                      | Load demo project                                 |
| `--headless`                  | Run headless                                      |
| `--gpu`                       | Use GPU compositor                                |
| `--json`                      | Output JSON                                       |
| `--bridge PORT`               | Drive desktop EffectCraft on PORT                 |
| `--save` / `--save-as`        | Persist project after mutations                   |
| `--automation-read-root DIR`  | Confine read access                               |
| `--automation-write-root DIR` | Confine write access                              |
| `--comp <id>`                 | Target composition ID                             |
| `--out <path>`                | Output file path                                  |
| `--format h264`               | Output format                                     |
| `--start` / `--end`           | Frame range                                       |
| `--fps`                       | Frames per second                                 |


---

**Total commands documented: 766** (matching `effectcraft-cli info`: 766 commands, 308 effects). Commands can be invoked via `effectcraft-cli exec <command-id> '{"key":"value"}' --project <file.ecproj> --save`.

---

## Mask-reveal Gaussian Blur usage example

psd-timelapse applies Gaussian Blur to the mask-reveal capsule shape layer to
soften the alpha track-matte edge at the reveal boundary:

```
effectcraft-cli exec effect.apply '{"layers": [<shapeId>], "effect": "ec.blur.gaussian"}' --project <file.ecproj> --save
effectcraft-cli exec prop.set '{"layer": <shapeId>, "path": "<paths[0]>/blurriness", "value": 40}' --project <file.ecproj> --save
```

`paths[0]` is read from the `effect.apply` response; the blurriness value is
the fixed constant `40`.