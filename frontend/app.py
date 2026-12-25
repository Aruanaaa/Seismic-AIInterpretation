import streamlit as st
import numpy as np
import matplotlib.pyplot as plt

from io import BytesIO
from matplotlib.colors import ListedColormap


# Page configuration
st.set_page_config(
    page_title="Seismic AI Interpretation",
    page_icon="🌍",
    layout="wide"
)


# Application header
st.title("Seismic AI Interpretation")

st.caption(
    "Automated Seismic Facies Interpretation "
    "Using Neural Networks"
)

st.divider()


# Sidebar
with st.sidebar:

    st.header("Project Information")

    st.write("Dataset: Netherlands F3")
    st.write("Architecture: U-Net")
    st.write("Number of classes: 6")

    st.divider()

    st.subheader("Model Status")

    st.warning("ML model is not connected yet")


# File loading and validation
def load_array(uploaded_file, is_mask=False):

    if uploaded_file.size > 10 * 1024 * 1024:
        raise ValueError("File exceeds the 10 MB limit.")

    buffer = BytesIO(uploaded_file.getvalue())

    if buffer.read(6) != b"\x93NUMPY":
        raise ValueError("Invalid NumPy file.")

    buffer.seek(0)

    version = np.lib.format.read_magic(buffer)

    if version == (1, 0):
        shape, _, dtype = (
            np.lib.format.read_array_header_1_0(buffer)
        )

    elif version == (2, 0):
        shape, _, dtype = (
            np.lib.format.read_array_header_2_0(buffer)
        )

    else:
        raise ValueError("Unsupported NPY version.")

    if len(shape) != 2 or min(shape) <= 0:
        raise ValueError("Expected a non-empty 2D array.")

    if shape[0] * shape[1] > 2_000_000:
        raise ValueError("Array is too large.")

    if dtype.kind not in "iuf":
        raise ValueError("Expected real numeric data.")

    expected_size = shape[0] * shape[1] * dtype.itemsize

    if uploaded_file.size - buffer.tell() != expected_size:
        raise ValueError("Invalid array size.")

    buffer.seek(0)

    data = np.load(
        buffer,
        allow_pickle=False
    )

    if not np.isfinite(data).all():
        raise ValueError("NaN or Inf values detected.")

    if is_mask:

        if data.dtype.kind not in "iu":
            raise ValueError(
                "Mask must contain integer class IDs."
            )

        if not np.isin(data, np.arange(6)).all():
            raise ValueError(
                "Mask contains invalid class IDs."
            )

    return data


# Upload section
st.header("1. Upload Seismic Data")

col1, col2 = st.columns(2)

with col1:

    seismic_file = st.file_uploader(
        "Upload seismic section (.npy)",
        type=["npy"],
        key="seismic"
    )

with col2:

    mask_file = st.file_uploader(
        "Upload ground truth mask (.npy) — optional",
        type=["npy"],
        key="mask"
    )


# Data processing
if seismic_file is not None:

    try:

        seismic_data = load_array(seismic_file)

        st.success("Seismic data loaded successfully.")

        st.header("2. Data Information")

        c1, c2, c3, c4 = st.columns(4)

        c1.metric(
            "Height",
            seismic_data.shape[0]
        )

        c2.metric(
            "Width",
            seismic_data.shape[1]
        )

        c3.metric(
            "Minimum",
            f"{seismic_data.min():.4f}"
        )

        c4.metric(
            "Maximum",
            f"{seismic_data.max():.4f}"
        )

        st.write("File name:", seismic_file.name)
        st.write("Data type:", str(seismic_data.dtype))
        st.write("File size:", seismic_file.size, "bytes")

        st.divider()

        st.header("3. Seismic Visualization")

        left, right = st.columns(2)

        with left:

            st.subheader("Seismic Section")

            fig, ax = plt.subplots(figsize=(10, 5))

            ax.imshow(
                seismic_data,
                cmap="gray",
                aspect="auto"
            )

            ax.set_xlabel("Crossline")
            ax.set_ylabel("Depth Sample")

            st.pyplot(fig)

            plt.close(fig)

        with right:

            st.subheader("Ground Truth Mask")

            if mask_file is not None:

                mask_data = load_array(
                    mask_file,
                    is_mask=True
                )

                if mask_data.shape != seismic_data.shape:
                    raise ValueError(
                        "Seismic and mask shapes do not match."
                    )

                colors = [
                    "#2563EB",
                    "#16A34A",
                    "#9333EA",
                    "#F97316",
                    "#DC2626",
                    "#EAB308"
                ]

                cmap = ListedColormap(colors)

                fig, ax = plt.subplots(figsize=(10, 5))

                image = ax.imshow(
                    mask_data,
                    cmap=cmap,
                    vmin=-0.5,
                    vmax=5.5,
                    interpolation="nearest",
                    aspect="auto"
                )

                ax.set_xlabel("Crossline")
                ax.set_ylabel("Depth Sample")

                fig.colorbar(
                    image,
                    ax=ax,
                    ticks=range(6),
                    label="Facies Class"
                )

                st.pyplot(fig)

                plt.close(fig)

                st.write(
                    "Available classes:",
                    np.unique(mask_data).tolist()
                )

                st.success(
                    "Ground truth mask loaded successfully."
                )

            else:

                st.info(
                    "Upload a ground truth mask "
                    "to compare the results."
                )

        st.divider()

        st.header("4. AI Interpretation")

        st.button(
            "Run Prediction",
            disabled=True
        )

        st.info(
            "Prediction will be available after "
            "ML model integration."
        )

    except (ValueError, OSError, EOFError, OverflowError) as error:

        st.error(f"File validation error: {error}")


else:

    st.info(
        "Upload a seismic .npy file to begin."
    )