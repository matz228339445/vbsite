from django.shortcuts import render
from django.http import HttpResponse
from core.forms import VidForm
import os
def index(request):
    if request.method == 'POST':
        form = VidForm(request.POST, request.FILES)
        if form.is_valid():
            form.save()
            os.chdir('fast-volleyball-tracking-inference')

            vd = os.listdir('videos')[0]
            os.system(f'uv run src/inference_onnx_seq9_gray_v2.py --video_path videos/{vd} --model_path models/VballNetV2_seq9_grayscale_320_h288_w512.onnx --output_dir output --only_csv')
            video_path = f'videos/{vd}'
            if os.path.isfile(video_path):
                os.remove(video_path)
        else:
            context = {'form': form}
            return render(request, 'core/index.html', context)
    context = {'form': VidForm()}
    return render(request, 'core/index.html', context)