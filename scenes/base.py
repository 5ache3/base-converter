import os

from manimlib import DOWN, Scene

IMAGE_DIR = "images"


class BaseScene(Scene):
    """Scene that writes its video (or still image) under a fixed output name."""

    # Scenes that draw a side table get a distinct file name when it is hidden,
    # so the two variants don't overwrite each other.
    has_table = False

    def __init__(self, output_name, animate=True, show_table=True, **kwargs):
        if self.has_table and not show_table:
            output_name += "-notable"
        # manim treats everything after a "." as the file extension, so write 12.375 as 12p375.
        output_name = output_name.replace(".", "p")
        self.output_name = output_name
        self.animated = animate
        self.show_table = show_table
        super().__init__(
            file_writer_config={"write_to_movie": animate, "file_name": output_name},
            **kwargs,
        )


def sit_points_on_baseline(row, chars):
    """A lone Tex(".") is vertically centred like a multiplication dot;
    move every radix point in `row` down to the digits' baseline."""
    digits = [m for m, c in zip(row, chars) if c != "."]
    if digits:
        for m, c in zip(row, chars):
            if c == ".":
                m.align_to(digits[0], DOWN)
    return row


def render(scene):
    """Run a BaseScene and return the path of the file it produced."""
    scene.run()
    if scene.animated:
        return str(scene.file_writer.get_movie_file_path())
    os.makedirs(IMAGE_DIR, exist_ok=True)
    path = os.path.join(IMAGE_DIR, f"{scene.output_name}.png")
    scene.get_image().save(path)
    return path
