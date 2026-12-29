import torch
import open_clip

class ClipEncoder:
    def __init__(self, model_name="ViT-B-32", pretrained="laion2b_s34b_b79k"):
        self.device="cuda" if torch.cuda.is_available() else "cpu"
        self.model, _, self.preprocess=open_clip.create_model_and_transforms(
            model_name,pretrained=pretrained,device=self.device)
        self.tokenizer=open_clip.get_tokenizer(model_name)
        self.model.eval()

    @torch.inference_mode()
    def encode_image(self, image_pil):
        tensor=self.preprocess(image_pil).unsqueeze(0).to(self.device)
        vector=self.model.encode_image(tensor)
        vector=vector/vector.norm(dim=-1,keepdim=True)
        return vector[0].cpu().tolist()

    @torch.inference_mode()
    def encode_text(self, texts):
        tokens=self.tokenizer(texts).to(self.device)
        vector=self.model.encode_text(tokens)
        vector=vector/vector.norm(dim=-1,keepdim=True)
        return vector.cpu().tolist()
