import os

from manimlib import Scene

IMAGE_DIR = "images"


class BaseScene(Scene):
    """Scene that writes its video (or still image) under a fixed output name."""

    # Scenes that draw a side table get a distinct file name when it is hidden,
    # so the two variants don't overwrite each other.
    has_table = False

    def __init__(self, output_name, animate=True, show_table=True, **kwargs):
        if self.has_table and not show_table:
            output_name += "-notable"
        self.output_name = output_name
        self.animated = animate
        self.show_table = show_table
        super().__init__(
            file_writer_config={"write_to_movie": animate, "file_name": output_name},
            **kwargs,
        )


def render(scene):
    """Run a BaseScene and return the path of the file it produced."""
    scene.run()
    if scene.animated:
        return str(scene.file_writer.get_movie_file_path())
    os.makedirs(IMAGE_DIR, exist_ok=True)
    path = os.path.join(IMAGE_DIR, f"{scene.output_name}.png")
    scene.get_image().save(path)
    return path
