BOREBRIDGE 1.0.2 — Release candidate

INSTALL
1. Stop the previous BoreBridge add-in in Fusion (Utilities > Scripts and Add-Ins).
2. Extract this ZIP. Replace the existing BoreBridge folder with the new one.
   Windows: %APPDATA%\Autodesk\Autodesk Fusion 360\API\AddIns
   macOS: ~/Library/Application Support/Autodesk/Autodesk Fusion 360/API/AddIns
   Alternatively add the extracted directory in Scripts and Add-Ins.
3. Run BoreBridge, and enable Run on Startup if desired.

USE
Choose Manual faces, Detect on selected bodies, Detect all root bodies, or Detect entire design.
For automatic modes click Scan, then review selected faces. Remove unwanted faces.
Set a fixed print layer height from 0.05 to 0.60 mm. Live preview is optional (off initially).
Click OK. A summary lists converted and skipped selections. Cancel discards preview.
Settings are remembered after a successful conversion. Ctrl+Z should undo the command.

SCOPE AND PRINTING
Only conventional unchamfered annular shoulders on solid bodies in parametric designs, with
counterbore axes parallel to the owning component's local Z axis. The part must be oriented
with its larger opening facing down in the slicer. No arbitrary axis or orientation detection.
Root and local nested components with exactly one occurrence are supported. Repeated or
externally linked components are skipped deliberately: make a component independent or edit
its source if necessary. Entire design detection only converts faces selected successfully.
Two cuts preserve original bore depth and clearance diameter but reduce seating area.
Review sliced toolpaths, layer alignment and strength for the particular application.

TEST PLAN
Use disposable copies. Verify manual and all three automatic modes on root and nested bodies.
Try 0.2 and 0.28 mm heights, mixed diameters, through-holes, bosses, narrow and converted holes.
Check linked and shared component exclusion. Check preview off/on, Cancel, Undo and settings.
Print a test coupon with supports disabled and verify fit. See TESTING.txt.
Python syntax and mock checks passed; not executed in Autodesk Fusion. Not yet App Store certified.
