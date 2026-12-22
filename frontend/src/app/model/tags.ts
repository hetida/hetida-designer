import { Utils } from '../utils/utils';
import { Transformation } from './transformation';

/**
 * Reserved tag of the base components and workflows shipped with hetida designer.
 * They cannot get new revisions in the frontend, since these could conflict with
 * revisions shipped with later versions, and copies of them lose the tag.
 */
export const BASE_TAG = 'base';

export const MAX_TAG_LENGTH = 30;

/**
 * How several tags of a filter are combined, as in the query parameter tag_conjunction
 */
export type TagConjunction = 'or' | 'and';

// the same characters as in the backend (hetdesrun/models/tags.py)
const tagPattern = /^[\p{L}\p{N}_.-]+$/u;

export function isBaseTransformation(transformation: Transformation): boolean {
  return transformation.tags?.includes(BASE_TAG) ?? false;
}

export function isBaseTag(tag: string): boolean {
  return tag.toLowerCase() === BASE_TAG;
}

/**
 * All tags of the transformations, the most frequently used first
 */
export function tagsInUse(transformations: Transformation[]): string[] {
  const frequencies = new Map<string, number>();
  for (const transformation of transformations) {
    for (const tag of transformation.tags ?? []) {
      frequencies.set(tag, (frequencies.get(tag) ?? 0) + 1);
    }
  }
  return Array.from(frequencies.keys()).sort(
    (tagA, tagB) =>
      frequencies.get(tagB) - frequencies.get(tagA) ||
      Utils.string.compare(tagA, tagB)
  );
}

/**
 * The tag for an entered text, normalized like in the backend
 *
 * If the text only differs from an existing tag by upper and lower case, this is the existing
 * tag. Other applications filter by the exact tag, so two spellings are rarely intended.
 */
export function tagFromText(text: string, existingTags: string[]): string {
  const tag = text.trim().normalize('NFC');
  if (existingTags.includes(tag)) {
    return tag;
  }
  return (
    existingTags.find(
      existingTag => existingTag.toLowerCase() === tag.toLowerCase()
    ) ?? tag
  );
}

/**
 * Why a tag cannot be added to a component or workflow, null if it can
 */
export function tagRejection(tag: string): string | null {
  if (isBaseTag(tag)) {
    return `"${tag}" is reserved for the components and workflows shipped with hetida designer.`;
  }
  if (!tagPattern.test(tag)) {
    return 'Tags can only contain letters, digits, "-", "_" and ".", no spaces.';
  }
  if (tag.length > MAX_TAG_LENGTH) {
    return `Tags can have at most ${MAX_TAG_LENGTH} characters.`;
  }
  return null;
}

/**
 * Whether a transformation has at least one (or) / all (and) of the tags, always if there are none
 */
export function hasTags(
  transformation: Transformation,
  tags: string[],
  conjunction: TagConjunction
): boolean {
  if (tags.length === 0) {
    return true;
  }
  const hasTag = (tag: string) => transformation.tags?.includes(tag) ?? false;
  return conjunction === 'and' ? tags.every(hasTag) : tags.some(hasTag);
}
