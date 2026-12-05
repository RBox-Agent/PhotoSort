from __future__ import annotations
import os
from pathlib import Path
import streamlit as st
from photosort_core import (DEFAULT_CATEGORIES, REVIEW, OUTPUT,
    create_plan, apply_plan, load_plan, parse_user_categories, reassign_review,
    journals, undo_journal, category_name)

DISCOVERY = os.environ.get('PHOTOSORT_EDITION') == '0.2'

st.set_page_config(page_title='PhotoSort Agent ' + ('v0.2' if DISCOVERY else 'v0.1'),
                   page_icon='🗂️', layout='wide')
st.title('🗂️ PhotoSort Agent ' + ('v0.2 — Discovery' if DISCOVERY else 'v0.1 — OpenCLIP'))
st.caption('Local image analysis · Full scan before moving · No overwrite · Move journal and undo')
st.warning('Try a copied folder first. AI classification is imperfect; review the proposed plan before moving originals.')
root_value = st.text_input('Folder containing your pictures', value=st.session_state.get('root_value', ''))
if not root_value.strip():
    st.info('Enter a local Windows folder path above to begin.')
    st.stop()
root = Path(root_value.strip().strip('"')).expanduser()
st.session_state['root_value'] = str(root)
if not root.is_dir():
    st.error('That folder does not exist. Enter a valid local folder path.')
    st.stop()

with st.expander('Scan and category settings', expanded=True):
    custom = st.text_area('Your suggested categories (commas or new lines)',
                          placeholder='Women, Cars, Planets, Dragons, Anime')
    add_defaults = st.checkbox('Include common built-in categories', value=True)
    min_score = st.slider('Minimum OpenCLIP similarity (below → Needs Review)',
                          0.10, 0.45, 0.19, step=0.01)
    min_margin = st.slider('Minimum difference between top choices',
                           0.0, 0.12, 0.015, step=0.005)
    if DISCOVERY:
        use_discovery = st.checkbox('Let local Ollama suggest new categories', value=True)
        support = st.number_input('Minimum pictures sharing a new category',
                                   1, 100, 3)
        st.caption('Discovery examines every picture before category creation. This may be slow on CPU; '
                   'results are cached for unchanged images.')
    else:
        use_discovery, support = False, 3
    auto_move = st.checkbox('Automatically move immediately after the full scan', value=False,
                            help='Enable for unattended sorting; otherwise inspect the plan first.')

scan_status = st.empty()
progress_bar = st.progress(0)

def update_progress(index, count, stage):
    progress_bar.progress(min(1.0, index / max(count, 1)),
                          text=f'{stage}: {index}/{count}')

if st.button('1. Analyze entire collection (no moves)', type='primary'):
    try:
        from classifiers import OpenCLIPClassifier, discover_subjects
        scan_status.info('Loading local OpenCLIP model...')
        classifier = OpenCLIPClassifier()
        suggested = parse_user_categories(custom)
        plan = create_plan(root, classifier, user_categories=suggested,
                           include_defaults=add_defaults,
                           discover=discover_subjects if use_discovery else None,
                           discover_min_count=int(support), min_score=min_score,
                           min_margin=min_margin, progress=update_progress)
        st.session_state['scan_complete'] = True
        if auto_move:
            outcome = apply_plan(root, plan, progress=update_progress)
            scan_status.success(f'Complete. {len(plan["entries"])} images analyzed; '
                                f'{outcome["moved"]} files moved automatically.')
            if outcome['skipped']:
                st.warning(f'{len(outcome["skipped"])} files were skipped, not overwritten.')
        else:
            scan_status.success(f'Complete. {len(plan["entries"])} images analyzed; NO files moved.')
    except Exception as exc:
        scan_status.error(str(exc))
        st.stop()

plan = load_plan(root)
if plan:
    st.subheader('2. Review the complete plan')
    st.caption(f'{len(plan["entries"])} pictures · discovered categories: '
               + (', '.join(plan['discovered_categories'][:40]) or 'none'))
    st.dataframe([{'Folder': name, 'Images': n} for name, n in
                  sorted(plan['category_counts'].items(), key=lambda kv: -kv[1])],
                 hide_index=True, use_container_width=True)
    not_moved = sum(1 for e in plan['entries'] if not e.get('destination'))
    st.info(f'{not_moved} scanned images are not yet moved. '
            f'The plan is saved in {OUTPUT}/.photosort_meta/scan_plan.json.')
    confirm = st.checkbox('I have reviewed the plan and want PhotoSort to MOVE the files.')
    if st.button('3. Move files into category folders', disabled=not confirm or not_moved):
        result = apply_plan(root, plan, progress=update_progress)
        st.success(f'Moved {result["moved"]} pictures. Journal: {result["journal"]}')
        if result['skipped']:
            st.warning(f'{len(result["skipped"])} files were skipped rather than overwritten.')
            st.json(result['skipped'][:30])
        st.rerun()

    if DISCOVERY:
        st.subheader('Needs Review — correct and reclassify')
        review = [(i, entry) for i, entry in enumerate(plan['entries'])
                  if entry['category'] == REVIEW and entry.get('destination')
                  and Path(entry['destination']).is_file()]
        st.write(f'{len(review)} images currently waiting for review.')
        if review:
            amount = st.slider('Images to show', 1, min(100, len(review)),
                               min(20, len(review)))
            choices = []
            for index, entry in review[:amount]:
                col_img, col_info = st.columns([1, 3])
                with col_img:
                    try:
                        st.image(entry['destination'], width=180)
                    except Exception:
                        st.caption('Thumbnail unavailable (possibly damaged image)')
                with col_info:
                    selected = st.checkbox(Path(entry['destination']).name,
                                           key=f'review_{root}_{index}')
                    st.caption('Reason: ' + entry['reason'] + ' | AI alternatives: '
                               + ', '.join(a['name'] for a in entry['alternatives'][:3]))
                    if selected:
                        choices.append(index)
            destination = st.text_input('Move selected images to category (existing or new)')
            if st.button('Apply category to selected pictures'):
                try:
                    if not choices or not category_name(destination):
                        raise ValueError('Select images and enter a valid category.')
                    result = reassign_review(root, choices, destination)
                    st.success(f'Reclassified {result["moved"]} images')
                    if result['errors']:
                        st.warning('; '.join(result['errors'][:5]))
                    st.rerun()
                except Exception as exc:
                    st.error(str(exc))

st.subheader('Undo an earlier move batch')
recent = [p for p in journals(root) if not p.with_suffix('.undone').exists()]
if recent:
    chosen = st.selectbox('Move journal', recent, format_func=lambda p: p.name)
    undo_confirm = st.checkbox('I understand that undo restores files only if the originals are available and unchanged.')
    if st.button('Undo selected journal', disabled=not undo_confirm):
        outcome = undo_journal(root, chosen)
        st.success(f'Restored {outcome["restored"]} images')
        if outcome['skipped']:
            st.warning(f'{len(outcome["skipped"])} moves could not be undone automatically.')
            st.json(outcome['skipped'][:20])
        st.rerun()
else:
    st.caption('No move journals yet.')
