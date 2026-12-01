# ComfyUI workflows

My ComfyUI workflows (UI format). To use one, drag the `.json` onto the ComfyUI canvas or copy it into `ComfyUI/user/default/workflows/`.

| Workflow | Description |
|---|---|
| `LTX-2.5_FLF_V2V_ICLoRA_Native_4K_8K.json` | LTX-2.5 video-to-video with first/last-frame guides, IC-LoRA and Tiled Fusion, built on the Native 4K/8K structure (target: RTX 3090, 24 GB) |
| `LTX-2.5_FLF_V2V_ICLoRA_SDR_to_HDR_Native_4K_8K.json` | Same FLF + IC-LoRA stage 1, then Lightricks' SDR-to-HDR Tiled Fusion pipeline: HDR-A (SDR-to-HDR IC-LoRA, FullHD) and HDR-B (refine-details IC-LoRA, 4K/8K, guided by the HDR-A result, as in Lightricks' HDR-to-HDR graph). Source through **yRead**; the decode is chained into ACEScct -> linear ACEScg, into **yWrite** (EXR) and **yViewer** (no video at the end) (read the EXRs as ACEScg in Nuke, not ACEScct) |
| `LTX-2.5_FLF_V2V_ICLoRA_SDR_to_HDR_Native_4K_8K_Subgraphs.json` | Same as the SDR-to-HDR workflow, tidied into subgraphs: Load Models, Prompt, Source Video + Sizes, Stage 1, SDR to HDR, Upscale, HDR Refine, Decode HDR. **Source + Sizes** has a `custom_size` switch: canvas = source aspect at a target megapixel count (snapped to /32), output = canvas x2 (x4 for 8K), for odd or small sources and long clips |
| `LTX-2.5_FLF_V2V_ICLoRA_SDR_to_HDR_Windowed_EXR_GGUF_Q6K.json` | The subgraph SDR-to-HDR workflow (GGUF Q6_K) for long clips on 32 GB: `custom_size` on by default, no full-length copy of HDR-A at output size (the refine guide resizes per window), and the final decode + ACEScg conversion + **yWrite** EXR run in a core **Start Loop / End Loop**, one time window per pass (WINDOWS = 6, 1 = no windowing), so no full-length output-size image is held in memory. Needs a ComfyUI with the looping nodes. yWrite's auto-increment is off (set the version yourself); no yViewer |
| `LTX-2.5_FLF_I2V_HDR_Two_Stage_Distilled.json` | Lightricks' native HDR image-to-video graph (`LTX-2.5_I2V_HDR_Two_Stage_Distilled.json` from ComfyUI-LTXVideo) with a **first and last frame**: EXR plates -> ACEScct, first frame locked at frame 0 (as in the original), last frame added as a guide at frame -1 in both stages (*LAST frame strength*, 0 = first frame only), guide frames cropped before the x2 upscale and before the decode. EXR (linear ACEScg) + HLG video out, with audio |
| `LTX-2.5_FLF_I2V_HDR_Two_Stage_Distilled_GGUF_Q6K.json` | Same, diffusion model as GGUF Q6_K and the Gemma comfy int8 text encoder; the LTX API text-encoding path is muted (it cannot read a .gguf) |
| `LTX-2.5_FLF_V2V_ICLoRA_TiledFusion.json` | Earlier single-pass Tiled Fusion version of the above |
| `*_GGUF_Q6K.json` (one per LTX workflow above) | Same workflows with the diffusion model loaded as GGUF Q6_K through Unet Loader (GGUF) ([ComfyUI-GGUF](https://github.com/city96/ComfyUI-GGUF)); the text encoder stays the Gemma comfy int8. Download links are in the "Downloads (GGUF Q6_K)" note in each workflow. |
| `image_flux3_klein_distilled_image_edit.json` | FLUX Klein distilled image edit |
| `Viewer_test.json` | Viewer test |

The SDR-to-HDR workflows use the studio nodes **yRead / yWrite** ([vfx_io](https://github.com/hbardak/vfx_io)) and **yViewer** ([vfx_viewer](https://github.com/hbardak/vfx_viewer)). Their 4K/8K pass also needs `ltx-2.5-22b-ic-lora-refine-details-1.0.safetensors` in `models/loras/` ([Lightricks/LTX-2.5-22b-IC-LoRA-Refine-Details](https://huggingface.co/Lightricks/LTX-2.5-22b-IC-LoRA-Refine-Details)).
