import {
  useCallback,
  useEffect,
  useMemo,
  useState,
} from "react";
import { useNavigate } from "react-router-dom";

import { getGlobalSearchData } from "../services/api";
import { toSearchItems } from "../services/resources";

function CommandPalette({ onClose }) {
  const navigate = useNavigate();

  const [query, setQuery] = useState("");
  const [items, setItems] = useState([]);
  const [loading, setLoading] =
    useState(false);

  const [
    selectedIndex,
    setSelectedIndex,
  ] = useState(0);

  useEffect(() => {
    let cancelled = false;

    async function loadSearchData() {
      try {
        setLoading(true);

        const data =
          await getGlobalSearchData();

        if (!cancelled) {
          setItems(toSearchItems(data));
        }
      } catch (error) {
        console.error(
          "Command palette loading error:",
          error
        );
      } finally {
        if (!cancelled) {
          setLoading(false);
        }
      }
    }

    void loadSearchData();

    return () => {
      cancelled = true;
    };
  }, []);

  const results = useMemo(() => {
    const normalizedQuery = query
      .trim()
      .toLowerCase();

    if (!normalizedQuery) {
      return items.slice(0, 8);
    }

    return items
      .filter((item) => {
        const searchableText = [
          item.name,
          item.type,
          item.namespace,
          item.status,
        ]
          .filter(Boolean)
          .join(" ")
          .toLowerCase();

        return searchableText.includes(
          normalizedQuery
        );
      })
      .slice(0, 10);
  }, [items, query]);

  const openResult = useCallback(
    (item) => {
      if (!item?.path) {
        return;
      }

      navigate(item.path);
      onClose();
    },
    [navigate, onClose]
  );

  useEffect(() => {
    function handleKeyboard(event) {
      if (event.key === "Escape") {
        onClose();
        return;
      }

      if (event.key === "ArrowDown") {
        event.preventDefault();

        setSelectedIndex((current) =>
          Math.min(
            current + 1,
            Math.max(
              results.length - 1,
              0
            )
          )
        );

        return;
      }

      if (event.key === "ArrowUp") {
        event.preventDefault();

        setSelectedIndex((current) =>
          Math.max(current - 1, 0)
        );

        return;
      }

      if (event.key === "Enter") {
        event.preventDefault();

        openResult(
          results[selectedIndex]
        );
      }
    }

    window.addEventListener(
      "keydown",
      handleKeyboard
    );

    return () => {
      window.removeEventListener(
        "keydown",
        handleKeyboard
      );
    };
  }, [
    onClose,
    openResult,
    results,
    selectedIndex,
  ]);

  return (
    <div
      className="command-overlay"
      onClick={onClose}
    >
      <div
        className="command-modal"
        role="dialog"
        aria-modal="true"
        aria-label="Command palette"
        onClick={(event) =>
          event.stopPropagation()
        }
      >
        <div className="command-header">
          <div>
            <h2>
              🔍 Search PlatformPilot
            </h2>

            <p>
              Search Pods, Deployments,
              Nodes, and Namespaces
            </p>
          </div>

          <span className="command-shortcut">
            ESC
          </span>
        </div>

        <input
          autoFocus
          placeholder="Search cluster resources..."
          className="command-input"
          value={query}
          onChange={(event) => {
            setQuery(event.target.value);
            setSelectedIndex(0);
          }}
        />

        <div className="command-results">
          {loading ? (
            <p className="command-message">
              Loading cluster resources...
            </p>
          ) : results.length === 0 ? (
            <p className="command-message">
              No resources found.
            </p>
          ) : (
            results.map(
              (item, index) => (
                <button
                  type="button"
                  className={`command-result ${
                    index ===
                    selectedIndex
                      ? "selected"
                      : ""
                  }`}
                  key={item.path}
                  onMouseEnter={() =>
                    setSelectedIndex(
                      index
                    )
                  }
                  onClick={() =>
                    openResult(item)
                  }
                >
                  <div className="command-result-main">
                    <span className="command-result-icon">
                      {item.icon}
                    </span>

                    <div>
                      <strong>
                        {item.name}
                      </strong>

                      <p>
                        {item.type}

                        {item.namespace
                          ? ` · ${item.namespace}`
                          : ""}
                      </p>
                    </div>
                  </div>

                  <span
                    className={`search-result-status ${
                      item.status
                        ?.toLowerCase()
                        .replaceAll(
                          " ",
                          "-"
                        ) || ""
                    }`}
                  >
                    {item.status ||
                      "Unknown"}
                  </span>
                </button>
              )
            )
          )}
        </div>

        <div className="command-footer">
          <span>↑ ↓ Navigate</span>
          <span>Enter Open</span>
          <span>Esc Close</span>
        </div>
      </div>
    </div>
  );
}

export default CommandPalette;