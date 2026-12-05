# ComfyUI workflows

My ComfyUI workflows (UI format). To use one, drag the `.json` onto the ComfyUI canvas or copy it into `ComfyUI/user/default/workflows/`.

| Workflow | Description |
|---|---|
| `LTX-2.5_FLF_V2V_ICLoRA_Native_4K_8K.json` | LTX-2.5 video-to-video with first/last-frame guides, IC-LoRA and Tiled Fusion, built on the Native 4K/8K structure (target: RTX 3090, 24 GB) |
| `LTX-2.5_FLF_V2V_ICLoRA_SDR_to_HDR_Native_4K_8K.json` | Same FLF + IC-LoRA stage 1, then Lightricks' SDR-to-HDR Tiled Fusion pipeline: HDR-A (SDR-to-HDR IC-LoRA, FullHD) and HDR-B (refine-details IC-LoRA, 4K/8K, guided by the HDR-A result, as in Lightricks' HDR-to-HDR graph). Source through **yRead**; the decode is chained into ACEScct -> linear ACEScg, into **yWrite** (EXR) and **yViewer** (no video at the end) (read the EXRs as ACEScg in Nuke, not ACEScct) |
| `LTX-2.5_FLF_V2V_ICLoRA_SDR_to_HDR_Native_4K_8K_Subgraphs.json` | Same as the SDR-to-HDR workflow, tidied into subgraphs: Load Models, Prompt, Source Video + Sizes, Stage 1, SDR to HDR, Upscale, HDR Refine, Decode HDR |
| `LTX-2.5_FLF_V2V_ICLoRA_TiledFusion.json` | Earlier single-pass Tiled Fusion version of the above |
| `LTX-2.5_Keyframe_Style_Transfer_Depth.json` | Style transfer from restyled keyframes onto a video: the reference video's depth (Video Depth Anything + union-control IC-LoRA) drives the motion, and 3 keyframes (1001, 1041, 1123, at indices 0 / 40 / 122) give the look. yRead in, yWrite / yViewer out. Generation only, no upscale yet. Needs [ComfyUI-Video-Depth-Anything](https://github.com/yuvraj108c/ComfyUI-Video-Depth-Anything) and `ltx-2.3-22b-ic-lora-union-control-ref0.5.safetensors` ([Lightricks/LTX-2.3-22b-IC-LoRA-Union-Control](https://huggingface.co/Lightricks/LTX-2.3-22b-IC-LoRA-Union-Control)) |
| `LTX-2.5_Ripple_Keyframes.json` | Edited keyframes carried through a plate with the **LTX Ripple** IC-LoRA ([WepeNerd/LTX-Ripple](https://huggingface.co/WepeNerd/LTX-Ripple), strength 1.35). Stage 1 at exactly half the plate (1920x800 for 3840x1600): the source plate is the guide, key 1 (1001) is pinned at index 0, keys 2 and 3 (1041, 1123 = indices 40 / 122) are wired but bypassed (Ripple is trained on the first frame only). Stage 2: latent x2 and refine-details IC-LoRA, tiled at full plate size. Keys go in uncompressed. **LOCAL EDIT** switch: comps the original plate back outside a matte (yRead with alpha). No audio. yRead in, yWrite / yViewer out |
| `*_GGUF_Q6K.json` (one per LTX workflow above) | Same workflows with the diffusion model loaded as GGUF Q6_K through Unet Loader (GGUF) ([ComfyUI-GGUF](https://github.com/city96/ComfyUI-GGUF)); the text encoder stays the Gemma comfy int8. Download links are in the "Downloads (GGUF Q6_K)" note in each workflow. |
| `image_flux3_klein_distilled_image_edit.json` | FLUX Klein distilled image edit |
| `Viewer_test.json` | Viewer test |

The SDR-to-HDR workflows use the studio nodes **yRead / yWrite** ([vfx_io](https://github.com/hbardak/vfx_io)) and **yViewer** ([vfx_viewer](https://github.com/hbardak/vfx_viewer)). Their 4K/8K pass also needs `ltx-2.5-22b-ic-lora-refine-details-1.0.safetensors` in `models/loras/` ([Lightricks/LTX-2.5-22b-IC-LoRA-Refine-Details](https://huggingface.co/Lightricks/LTX-2.5-22b-IC-LoRA-Refine-Details)).
