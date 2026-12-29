class ClipEncoder:

    def __init__(
        self,
        model_name="ViT-B-32",
        pretrained="laion2b_s34b_b79k"
    ):
        import torch
        import open_clip

        self.torch = torch

        self.device = (
            "cuda" if torch.cuda.is_available() else "cpu"
        )

        self.model, _, self.preprocess = (
            open_clip.create_model_and_transforms(
                model_name,
                pretrained=pretrained,
                device=self.device
            )
        )

        self.tokenizer = open_clip.get_tokenizer(model_name)

        self.model.eval()

    def encode_image(self, image_pil):

        with self.torch.inference_mode():

            tensor = self.preprocess(image_pil).unsqueeze(0).to(
                self.device
            )

            vector = self.model.encode_image(tensor)

            vector = vector / vector.norm(
                dim=-1,
                keepdim=True
            )

            return vector[0].cpu().tolist()

    def encode_text(self, texts):

        with self.torch.inference_mode():

            tokens = self.tokenizer(texts).to(self.device)

            vector = self.model.encode_text(tokens)

            vector = vector / vector.norm(
                dim=-1,
                keepdim=True
            )

            return vector.cpu().tolist()